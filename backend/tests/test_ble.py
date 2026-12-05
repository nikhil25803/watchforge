import asyncio
from types import SimpleNamespace

from watchforge.ble import CompleteEvent, DeviceEvent, scan_events


class FakeScanner:
    def __init__(self, callback):
        self.callback = callback

    async def __aenter__(self):
        self.callback(
            SimpleNamespace(address="device-1", name=None),
            SimpleNamespace(local_name=None, rssi=-70),
        )
        self.callback(
            SimpleNamespace(address="device-1", name="Watch One"),
            SimpleNamespace(local_name=None, rssi=-55),
        )
        self.callback(
            SimpleNamespace(address="device-2", name=None),
            SimpleNamespace(local_name="Watch Two", rssi=-80),
        )
        return self

    async def __aexit__(self, *args):
        return None


def test_scan_emits_unique_devices_and_name_upgrade() -> None:
    discovered_devices = {}

    async def collect_events():
        return [
            event
            async for event in scan_events(
                timeout_seconds=0.01,
                scanner_factory=FakeScanner,
                discovered_devices=discovered_devices,
            )
        ]

    events = asyncio.run(collect_events())

    assert events[:-1] == [
        DeviceEvent(id="device-1", name=None, rssi=-70),
        DeviceEvent(id="device-1", name="Watch One", rssi=-55),
        DeviceEvent(id="device-2", name="Watch Two", rssi=-80),
    ]
    assert events[-1] == CompleteEvent(device_count=2, duration_seconds=0.01)
    assert discovered_devices["device-1"].name == "Watch One"
    assert discovered_devices["device-2"].address == "device-2"
