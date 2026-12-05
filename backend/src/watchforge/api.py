import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from dataclasses import asdict

import uvicorn
from bleak.exc import BleakBluetoothNotAvailableError, BleakError
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from watchforge.ble import (
    CompleteEvent,
    DeviceEvent,
    HeartbeatEvent,
    scan_events,
)

logger = logging.getLogger(__name__)
app = FastAPI(
    title="WatchForge Local API",
    description="""
WatchForge's local HTTP API connects the Electron desktop application to the
operating system's Bluetooth Low Energy adapter.

`GET /search` stays open for 60 seconds and sends Server-Sent Events as devices
are discovered. The service is intended to run locally and has no authentication.
""",
    version="0.1.0",
    openapi_tags=[
        {"name": "System", "description": "Service readiness."},
        {"name": "Devices", "description": "Bluetooth Low Energy discovery."},
    ],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=[],
)

_scan_lock = asyncio.Lock()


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
        async for event in scan_events():
            if isinstance(event, DeviceEvent):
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
        _scan_lock.release()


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
            "description": "Another BLE scan is already active",
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["detail"],
                        "properties": {"detail": {"type": "string"}},
                    },
                    "example": {"detail": "A device search is already running."},
                }
            },
        },
    },
)
async def search_devices() -> StreamingResponse:
    if _scan_lock.locked():
        raise HTTPException(status_code=409, detail="A device search is already running.")

    await _scan_lock.acquire()
    return StreamingResponse(
        _device_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


def main() -> None:
    host = os.getenv("WATCHFORGE_HOST", "127.0.0.1")
    port = int(os.getenv("WATCHFORGE_PORT", "8765"))
    uvicorn.run(app, host=host, port=port)
