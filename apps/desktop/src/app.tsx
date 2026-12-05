import { useEffect, useRef, useState } from 'react';
import { Welcome } from '@watchforge/ui';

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

export function App() {
  const [introComplete, setIntroComplete] = useState(false);
  const [devices, setDevices] = useState<Record<string, DiscoveredDevice>>({});
  const [searching, setSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [remainingSeconds, setRemainingSeconds] = useState(SCAN_DURATION_SECONDS);
  const [error, setError] = useState<string | null>(null);
  const sourceRef = useRef<EventSource | null>(null);
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    const introTimer = setTimeout(() => setIntroComplete(true), INTRO_DELAY_MS);
    return () => clearTimeout(introTimer);
  }, []);

  useEffect(
    () => () => {
      sourceRef.current?.close();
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

  return (
    <div className="app">
      <Welcome compact={introComplete} />

      {introComplete && (
        <main className="device-search">
          <button className="search-button" disabled={searching} onClick={startSearch} type="button">
            {searching
              ? `Searching… ${remainingSeconds}s`
              : hasSearched
                ? 'Search again'
                : 'Search devices'}
          </button>

          <div className="search-status" aria-live="polite">
            {error && <p className="search-error" role="alert">{error}</p>}
            {!error && searching && sortedDevices.length === 0 && <p>Scanning for nearby devices…</p>}
            {!error && !searching && hasSearched && sortedDevices.length === 0 && (
              <p>No BLE devices found.</p>
            )}
          </div>

          {sortedDevices.length > 0 && (
            <ul className="device-list" aria-label="Discovered Bluetooth devices">
              {sortedDevices.map((device) => (
                <li className="device" key={device.id}>
                  <div>
                    <strong>{device.name ?? 'Unknown device'}</strong>
                    <span>{device.id}</span>
                  </div>
                  <span className="device__signal">{device.rssi} dBm</span>
                </li>
              ))}
            </ul>
          )}
        </main>
      )}
    </div>
  );
}
