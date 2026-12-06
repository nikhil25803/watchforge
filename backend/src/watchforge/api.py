import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Any, Literal

import uvicorn
from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakBluetoothNotAvailableError, BleakError
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from watchforge.ble import (
    CompleteEvent,
    DeviceEvent,
    HeartbeatEvent,
    scan_events,
)

logger = logging.getLogger(__name__)


class ConnectRequest(BaseModel):
    device_id: str = Field(min_length=1)


class ConnectedDevice(BaseModel):
    id: str
    name: str | None
    rssi: int
    service_count: int


class ConnectionResponse(BaseModel):
    status: Literal["connected"]
    device: ConnectedDevice


_operation_lock = asyncio.Lock()
_discovered_devices: dict[str, BLEDevice] = {}
_discovered_details: dict[str, DeviceEvent] = {}
_connected_client: Any | None = None
_connection: ConnectionResponse | None = None
_client_factory = BleakClient


def _on_disconnect(client: Any) -> None:
    global _connected_client, _connection
    if client is _connected_client:
        _connected_client = None
        _connection = None


async def _disconnect_client() -> None:
    global _connected_client, _connection
    client = _connected_client
    _connected_client = None
    _connection = None
    if client is not None and client.is_connected:
        await client.disconnect()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await _disconnect_client()


app = FastAPI(
    title="WatchForge Local API",
    description="""
WatchForge's local HTTP API connects the Electron desktop application to the
operating system's Bluetooth Low Energy adapter.

`GET /search` streams discoveries, while `POST /connect` and `POST /disconnect`
manage one active watch connection. The service is local and has no authentication.
""",
    version="0.1.1",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "System", "description": "Service readiness."},
        {"name": "Devices", "description": "Bluetooth Low Energy discovery and connection."},
    ],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=[],
)


def _sse(event: str, data: dict[str, object]) -> str:
    payload = json.dumps(data, separators=(",", ":"))
    return f"event: {event}\ndata: {payload}\n\n"


@app.get(
    "/health",
    tags=["System"],
    summary="Check backend readiness",
    description="Returns immediately when the local API is ready to accept requests.",
)
async def health() -> dict[str, str]:
    return {"status": "ok"}


async def _device_stream() -> AsyncIterator[str]:
    try:
        async for event in scan_events(discovered_devices=_discovered_devices):
            if isinstance(event, DeviceEvent):
                _discovered_details[event.id] = event
                yield _sse("device", asdict(event))
            elif isinstance(event, CompleteEvent):
                yield _sse("complete", asdict(event))
            elif isinstance(event, HeartbeatEvent):
                yield ": keep-alive\n\n"
    except BleakBluetoothNotAvailableError:
        yield _sse(
            "scan-error",
            {
                "code": "bluetooth_unavailable",
                "message": "Bluetooth is unavailable or permission was denied.",
            },
        )
    except BleakError:
        logger.exception("Bluetooth scan failed")
        yield _sse(
            "scan-error",
            {
                "code": "scan_failed",
                "message": "Bluetooth device search failed.",
            },
        )
    except Exception:
        logger.exception("Unexpected Bluetooth scan failure")
        yield _sse(
            "scan-error",
            {
                "code": "scan_failed",
                "message": "Bluetooth device search failed.",
            },
        )
    finally:
        _operation_lock.release()


@app.get(
    "/search",
    tags=["Devices"],
    operation_id="searchDevices",
    summary="Search for nearby BLE devices",
    description="""
Starts one 60-second Bluetooth Low Energy scan and streams discoveries as SSE.

Events:

- `device`: a new device, or a name update for a previously anonymous device
- `complete`: terminal event containing the number of unique devices
- `scan-error`: terminal event when Bluetooth is unavailable or scanning fails

Only one search may run at a time. Device identifiers are platform-specific and
must be treated as opaque strings.
""",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "60-second BLE scan event stream",
            "content": {
                "text/event-stream": {
                    "schema": {"type": "string"},
                    "examples": {
                        "device": {
                            "summary": "Device discovered",
                            "value": 'event: device\ndata: {"id":"device-id","name":"Watch","rssi":-58}\n\n',
                        },
                        "complete": {
                            "summary": "Scan completed",
                            "value": 'event: complete\ndata: {"device_count":1,"duration_seconds":60}\n\n',
                        },
                    },
                }
            },
        },
        409: {
            "description": "Bluetooth is scanning or a device is connected",
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["detail"],
                        "properties": {"detail": {"type": "string"}},
                    },
                    "example": {"detail": "Bluetooth is already in use."},
                }
            },
        },
    },
)
async def search_devices() -> StreamingResponse:
    if _connected_client is not None or _operation_lock.locked():
        raise HTTPException(status_code=409, detail="Bluetooth is already in use.")

    await _operation_lock.acquire()
    _discovered_devices.clear()
    _discovered_details.clear()
    return StreamingResponse(
        _device_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post(
    "/connect",
    tags=["Devices"],
    operation_id="connectDevice",
    response_model=ConnectionResponse,
    summary="Connect to a discovered BLE device",
    responses={
        404: {"description": "The device was not found in the latest search"},
        409: {"description": "Bluetooth is busy or another device is connected"},
        503: {"description": "The operating system could not connect to the device"},
    },
)
async def connect_device(request: ConnectRequest) -> ConnectionResponse:
    global _connected_client, _connection

    if _connection is not None:
        if _connection.device.id == request.device_id:
            return _connection
        raise HTTPException(status_code=409, detail="Another device is already connected.")

    device = _discovered_devices.get(request.device_id)
    details = _discovered_details.get(request.device_id)
    if device is None or details is None:
        raise HTTPException(
            status_code=404, detail="Search for this device again before connecting."
        )

    try:
        await asyncio.wait_for(_operation_lock.acquire(), timeout=2)
    except TimeoutError as error:
        raise HTTPException(status_code=409, detail="Bluetooth is busy. Try again.") from error

    client = None
    try:
        client = _client_factory(device, disconnected_callback=_on_disconnect, timeout=30)
        await client.connect()
        if not client.is_connected:
            raise BleakError("Device did not remain connected")

        connected_device = ConnectedDevice(
            id=details.id,
            name=client.name or details.name,
            rssi=details.rssi,
            service_count=len(list(client.services)),
        )
        _connected_client = client
        _connection = ConnectionResponse(status="connected", device=connected_device)
        return _connection
    except BleakError as error:
        if client is not None and client.is_connected:
            await client.disconnect()
        raise HTTPException(status_code=503, detail="Could not connect to this device.") from error
    finally:
        _operation_lock.release()


@app.post(
    "/disconnect",
    tags=["Devices"],
    operation_id="disconnectDevice",
    summary="Disconnect the active BLE device",
)
async def disconnect_device() -> dict[str, str]:
    async with _operation_lock:
        await _disconnect_client()
    return {"status": "disconnected"}


def main() -> None:
    host = os.getenv("WATCHFORGE_HOST", "127.0.0.1")
    port = int(os.getenv("WATCHFORGE_PORT", "8765"))
    uvicorn.run(app, host=host, port=port)
