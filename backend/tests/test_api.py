import asyncio
from types import SimpleNamespace

import httpx
import pytest
from bleak.exc import BleakError

import watchforge.api as api
from watchforge.ble import CompleteEvent, DeviceEvent


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_api_state(monkeypatch):
    api._operation_lock = asyncio.Lock()
    api._discovered_devices.clear()
    api._discovered_details.clear()
    api._connected_client = None
    api._connection = None
    monkeypatch.setattr(api, "_client_factory", api.BleakClient)


@pytest.mark.anyio
async def test_search_streams_devices_and_completion(monkeypatch) -> None:
    async def successful_scan(**_):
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
    async def failed_scan(**_):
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

    async def slow_scan(**_):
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


class FakeClient:
    def __init__(self, device, disconnected_callback, timeout):
        self.device = device
        self.disconnected_callback = disconnected_callback
        self.timeout = timeout
        self.name = "Connected Watch"
        self.services = ["service-1", "service-2"]
        self.is_connected = False

    async def connect(self):
        self.is_connected = True

    async def disconnect(self):
        self.is_connected = False
        self.disconnected_callback(self)


@pytest.mark.anyio
async def test_connects_discovered_device_and_disconnects(monkeypatch) -> None:
    device = SimpleNamespace(address="device-1", name="Nearby Watch")
    api._discovered_devices["device-1"] = device
    api._discovered_details["device-1"] = DeviceEvent(
        id="device-1", name="Nearby Watch", rssi=-42
    )
    monkeypatch.setattr(api, "_client_factory", FakeClient)

    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/connect", json={"device_id": "device-1"})
        disconnected = await client.post("/disconnect")

    assert response.status_code == 200
    assert response.json() == {
        "status": "connected",
        "device": {
            "id": "device-1",
            "name": "Connected Watch",
            "rssi": -42,
            "service_count": 2,
        },
    }
    assert disconnected.json() == {"status": "disconnected"}
    assert api._connected_client is None


@pytest.mark.anyio
async def test_connect_rejects_unknown_device() -> None:
    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/connect", json={"device_id": "missing"})

    assert response.status_code == 404


@pytest.mark.anyio
async def test_connect_reports_ble_failure(monkeypatch) -> None:
    class FailingClient(FakeClient):
        async def connect(self):
            raise BleakError("connection failed")

    api._discovered_devices["device-1"] = SimpleNamespace(address="device-1")
    api._discovered_details["device-1"] = DeviceEvent(
        id="device-1", name="Watch", rssi=-55
    )
    monkeypatch.setattr(api, "_client_factory", FailingClient)

    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/connect", json={"device_id": "device-1"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Could not connect to this device."}


@pytest.mark.anyio
async def test_connect_rejects_a_second_device() -> None:
    api._connection = api.ConnectionResponse(
        status="connected",
        device=api.ConnectedDevice(
            id="device-1", name="Watch One", rssi=-42, service_count=2
        ),
    )

    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/connect", json={"device_id": "device-2"})

    assert response.status_code == 409
    assert response.json() == {"detail": "Another device is already connected."}


@pytest.mark.anyio
async def test_shutdown_disconnects_active_device() -> None:
    client = FakeClient(SimpleNamespace(address="device-1"), lambda _: None, 30)
    await client.connect()
    api._connected_client = client

    async with api.lifespan(api.app):
        pass

    assert client.is_connected is False
    assert api._connected_client is None


def test_openapi_documents_connection_contract() -> None:
    paths = api.app.openapi()["paths"]

    assert paths["/connect"]["post"]["operationId"] == "connectDevice"
    assert paths["/disconnect"]["post"]["operationId"] == "disconnectDevice"


@pytest.mark.anyio
async def test_health_reports_readiness() -> None:
    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
