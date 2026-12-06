import { Welcome } from '@watchforge/ui';
import { useEffect, useRef, useState } from 'react';

const API_URL = 'http://127.0.0.1:8765';
const INTRO_DELAY_MS = 5_000;
const SCAN_DURATION_SECONDS = 60;

type DiscoveredDevice = {
  id: string;
  name: string | null;
  rssi: number;
};

type ScanError = {
  code: string;
  message: string;
};

type ConnectedDevice = DiscoveredDevice & {
  service_count: number;
};

type ConnectionResponse = {
  status: 'connected';
  device: ConnectedDevice;
};

export function App() {
  const [introComplete, setIntroComplete] = useState(false);
  const [devices, setDevices] = useState<Record<string, DiscoveredDevice>>({});
  const [searching, setSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [remainingSeconds, setRemainingSeconds] = useState(SCAN_DURATION_SECONDS);
  const [error, setError] = useState<string | null>(null);
  const [selectedDevice, setSelectedDevice] = useState<DiscoveredDevice | null>(null);
  const [connectedDevice, setConnectedDevice] = useState<ConnectedDevice | null>(null);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const sourceRef = useRef<EventSource | null>(null);
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const connectionRequestRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const introTimer = setTimeout(() => setIntroComplete(true), INTRO_DELAY_MS);
    return () => clearTimeout(introTimer);
  }, []);

  useEffect(
    () => () => {
      sourceRef.current?.close();
      connectionRequestRef.current?.abort();
      if (countdownRef.current) clearInterval(countdownRef.current);
    },
    [],
  );

  const stopSearch = (source: EventSource): void => {
    source.close();
    if (sourceRef.current === source) sourceRef.current = null;
    if (countdownRef.current) clearInterval(countdownRef.current);
    countdownRef.current = null;
    setSearching(false);
  };

  const startSearch = (): void => {
    sourceRef.current?.close();
    if (countdownRef.current) clearInterval(countdownRef.current);

    setDevices({});
    setError(null);
    setHasSearched(true);
    setSearching(true);
    setRemainingSeconds(SCAN_DURATION_SECONDS);

    const source = new EventSource(`${API_URL}/search`);
    sourceRef.current = source;
    countdownRef.current = setInterval(() => {
      setRemainingSeconds((seconds) => Math.max(0, seconds - 1));
    }, 1_000);

    const invalidEvent = (): void => {
      setError('The WatchForge backend returned an invalid response.');
      stopSearch(source);
    };

    source.addEventListener('device', (event) => {
      try {
        const device = JSON.parse((event as MessageEvent<string>).data) as DiscoveredDevice;
        setDevices((current) => ({ ...current, [device.id]: device }));
      } catch {
        invalidEvent();
      }
    });

    source.addEventListener('complete', () => {
      setRemainingSeconds(0);
      stopSearch(source);
    });

    source.addEventListener('scan-error', (event) => {
      try {
        const scanError = JSON.parse((event as MessageEvent<string>).data) as ScanError;
        setError(scanError.message);
        stopSearch(source);
      } catch {
        invalidEvent();
      }
    });

    source.onerror = () => {
      if (sourceRef.current !== source) return;
      setError('Cannot reach the WatchForge backend. Start it and try again.');
      stopSearch(source);
    };
  };

  const sortedDevices = Object.values(devices).sort((left, right) => right.rssi - left.rssi);

  const connectDevice = async (device: DiscoveredDevice): Promise<void> => {
    connectionRequestRef.current?.abort();
    const controller = new AbortController();
    connectionRequestRef.current = controller;
    setConnecting(true);
    setConnectedDevice(null);
    setConnectionError(null);

    try {
      const response = await fetch(`${API_URL}/connect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ device_id: device.id }),
        signal: controller.signal,
      });
      const payload = (await response.json()) as ConnectionResponse | { detail?: string };
      if (!response.ok) {
        throw new Error(
          'detail' in payload && payload.detail ? payload.detail : 'Connection failed.',
        );
      }
      setConnectedDevice((payload as ConnectionResponse).device);
    } catch (requestError) {
      if ((requestError as Error).name !== 'AbortError') {
        setConnectionError(
          requestError instanceof Error
            ? requestError.message
            : 'Could not connect to this device.',
        );
      }
    } finally {
      if (connectionRequestRef.current === controller) {
        connectionRequestRef.current = null;
        setConnecting(false);
      }
    }
  };

  const selectDevice = (device: DiscoveredDevice): void => {
    if (sourceRef.current) stopSearch(sourceRef.current);
    setSelectedDevice(device);
    void connectDevice(device);
  };

  const disconnectDevice = async (): Promise<void> => {
    connectionRequestRef.current?.abort();
    setDisconnecting(true);
    setConnectionError(null);
    try {
      const response = await fetch(`${API_URL}/disconnect`, { method: 'POST' });
      if (!response.ok) throw new Error('Could not disconnect from this device.');
      setSelectedDevice(null);
      setConnectedDevice(null);
      setSidebarCollapsed(false);
    } catch (requestError) {
      setConnectionError(
        requestError instanceof Error
          ? requestError.message
          : 'Could not disconnect from this device.',
      );
    } finally {
      setDisconnecting(false);
    }
  };

  if (selectedDevice) {
    const shownDevice = connectedDevice ?? selectedDevice;
    const status = connecting ? 'Connecting' : connectedDevice ? 'Connected' : 'Connection failed';

    return (
      <div className={`dashboard ${sidebarCollapsed ? 'dashboard--collapsed' : ''}`}>
        <aside className="sidebar">
          <div className="sidebar__brand" role="img" aria-label="WatchForge">
            <span className="sidebar__brand-full">WatchForge</span>
            <span className="sidebar__brand-short" aria-hidden="true">
              W
            </span>
          </div>

          <nav aria-label="Main navigation">
            <button
              className="sidebar__item sidebar__item--active"
              type="button"
              aria-current="page"
            >
              <span className="sidebar__icon" aria-hidden="true">
                ◆
              </span>
              <span className="sidebar__label">Dashboard</span>
            </button>
          </nav>

          <div className="sidebar__actions">
            <button
              className="sidebar__item"
              disabled={disconnecting}
              onClick={() => void disconnectDevice()}
              type="button"
              title="Disconnect and return to search"
            >
              <span className="sidebar__icon" aria-hidden="true">
                ←
              </span>
              <span className="sidebar__label">
                {disconnecting ? 'Disconnecting…' : 'Disconnect'}
              </span>
            </button>
            <button
              className="sidebar__item"
              onClick={() => setSidebarCollapsed((collapsed) => !collapsed)}
              type="button"
              aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              <span className="sidebar__icon" aria-hidden="true">
                {sidebarCollapsed ? '›' : '‹'}
              </span>
              <span className="sidebar__label">Collapse</span>
            </button>
          </div>
        </aside>

        <main className="dashboard__content">
          <header className="dashboard__header">
            <div>
              <p className="eyebrow">Dashboard</p>
              <h1>{shownDevice.name ?? 'Unknown device'}</h1>
            </div>
            <span
              className={`connection-status connection-status--${status.toLowerCase().replace(' ', '-')}`}
            >
              {status}
            </span>
          </header>

          {connectionError && (
            <div className="connection-error" role="alert">
              <p>{connectionError}</p>
              <button onClick={() => void connectDevice(selectedDevice)} type="button">
                Try again
              </button>
            </div>
          )}

          <section className="device-details" aria-labelledby="device-details-title">
            <div className="device-details__heading">
              <div>
                <p className="eyebrow">Connected device</p>
                <h2 id="device-details-title">Details</h2>
              </div>
              {connecting && <span className="connection-pulse" aria-hidden="true" />}
            </div>

            <dl>
              <div>
                <dt>Name</dt>
                <dd>{shownDevice.name ?? 'Unknown device'}</dd>
              </div>
              <div>
                <dt>Device ID</dt>
                <dd>{shownDevice.id}</dd>
              </div>
              <div>
                <dt>Signal</dt>
                <dd>{shownDevice.rssi} dBm</dd>
              </div>
              <div>
                <dt>GATT services</dt>
                <dd>{connectedDevice?.service_count ?? '—'}</dd>
              </div>
            </dl>
          </section>
        </main>
      </div>
    );
  }

  return (
    <div className="app">
      <Welcome compact={introComplete} />

      {introComplete && (
        <main className="device-search">
          <button
            className="search-button"
            disabled={searching}
            onClick={startSearch}
            type="button"
          >
            {searching
              ? `Searching… ${remainingSeconds}s`
              : hasSearched
                ? 'Search again'
                : 'Search devices'}
          </button>

          <div className="search-status" aria-live="polite">
            {error && (
              <p className="search-error" role="alert">
                {error}
              </p>
            )}
            {!error && searching && sortedDevices.length === 0 && (
              <p>Scanning for nearby devices…</p>
            )}
            {!error && !searching && hasSearched && sortedDevices.length === 0 && (
              <p>No BLE devices found.</p>
            )}
          </div>

          {sortedDevices.length > 0 && (
            <ul className="device-list" aria-label="Discovered Bluetooth devices">
              {sortedDevices.map((device) => (
                <li className="device" key={device.id}>
                  <button onClick={() => selectDevice(device)} type="button">
                    <div>
                      <strong>{device.name ?? 'Unknown device'}</strong>
                      <span>{device.id}</span>
                    </div>
                    <span className="device__signal">{device.rssi} dBm</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </main>
      )}
    </div>
  );
}
