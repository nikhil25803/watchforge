import asyncio

import httpx
import pytest
from bleak.exc import BleakError

import watchforge.api as api
from watchforge.ble import CompleteEvent, DeviceEvent


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_search_streams_devices_and_completion(monkeypatch) -> None:
    async def successful_scan():
        yield DeviceEvent(id="device-1", name="Watch", rssi=-58)
        yield CompleteEvent(device_count=1, duration_seconds=60)

    monkeypatch.setattr(api, "scan_events", successful_scan)

    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/search")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert 'event: device\ndata: {"id":"device-1","name":"Watch","rssi":-58}' in response.text
    assert 'event: complete\ndata: {"device_count":1,"duration_seconds":60}' in response.text


@pytest.mark.anyio
async def test_search_streams_bleak_failure(monkeypatch) -> None:
    async def failed_scan():
        if False:
            yield
        raise BleakError("adapter failed")

    monkeypatch.setattr(api, "scan_events", failed_scan)

    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/search")

    assert response.status_code == 200
    assert "event: scan-error" in response.text
    assert '"code":"scan_failed"' in response.text


@pytest.mark.anyio
async def test_search_rejects_concurrent_scan(monkeypatch) -> None:
    started = asyncio.Event()
    release = asyncio.Event()

    async def slow_scan():
        started.set()
        await release.wait()
        yield CompleteEvent(device_count=0, duration_seconds=60)

    monkeypatch.setattr(api, "scan_events", slow_scan)
    transport = httpx.ASGITransport(app=api.app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first_request = asyncio.create_task(client.get("/search"))
        await started.wait()

        second_response = await client.get("/search")
        assert second_response.status_code == 409

        release.set()
        first_response = await first_request
        assert first_response.status_code == 200


def test_openapi_documents_sse_contract() -> None:
    search = api.app.openapi()["paths"]["/search"]["get"]

    assert search["operationId"] == "searchDevices"
    assert "text/event-stream" in search["responses"]["200"]["content"]
    assert "409" in search["responses"]


@pytest.mark.anyio
async def test_health_reports_readiness() -> None:
    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
