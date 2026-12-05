import asyncio
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Any

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

SCAN_DURATION_SECONDS = 60
HEARTBEAT_INTERVAL_SECONDS = 10


@dataclass(frozen=True, slots=True)
class DeviceEvent:
    id: str
    name: str | None
    rssi: int


@dataclass(frozen=True, slots=True)
class HeartbeatEvent:
    pass


@dataclass(frozen=True, slots=True)
class CompleteEvent:
    device_count: int
    duration_seconds: float


type ScanEvent = DeviceEvent | HeartbeatEvent | CompleteEvent


async def scan_events(
    timeout_seconds: float = SCAN_DURATION_SECONDS,
    *,
    scanner_factory: Callable[..., Any] = BleakScanner,
    discovered_devices: dict[str, BLEDevice] | None = None,
) -> AsyncIterator[ScanEvent]:
    queue: asyncio.Queue[DeviceEvent] = asyncio.Queue()
    seen: dict[str, DeviceEvent] = {}

    def on_detection(device: BLEDevice, advertisement: AdvertisementData) -> None:
        if discovered_devices is not None:
            discovered_devices[device.address] = device

        name = advertisement.local_name or device.name
        discovered = DeviceEvent(
            id=device.address,
            name=name,
            rssi=advertisement.rssi,
        )
        previous = seen.get(discovered.id)

        if previous is None or (previous.name is None and discovered.name is not None):
            seen[discovered.id] = discovered
            queue.put_nowait(discovered)

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds

    async with scanner_factory(on_detection):
        while (remaining := deadline - loop.time()) > 0:
            try:
                yield await asyncio.wait_for(
                    queue.get(),
                    timeout=min(HEARTBEAT_INTERVAL_SECONDS, remaining),
                )
            except TimeoutError:
                if loop.time() < deadline:
                    yield HeartbeatEvent()

    yield CompleteEvent(
        device_count=len(seen),
        duration_seconds=timeout_seconds,
    )
