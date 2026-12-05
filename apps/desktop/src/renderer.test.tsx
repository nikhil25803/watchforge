import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from './app';

class MockEventSource extends EventTarget {
  static instances: MockEventSource[] = [];

  onerror: ((event: Event) => void) | null = null;
  readonly url: string;
  readonly close = vi.fn();

  constructor(url: string | URL) {
    super();
    this.url = url.toString();
    MockEventSource.instances.push(this);
  }

  emit(type: string, data: object): void {
    this.dispatchEvent(new MessageEvent(type, { data: JSON.stringify(data) }));
  }
}

describe('device search', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.stubGlobal('EventSource', MockEventSource);
    MockEventSource.instances = [];
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('reveals search after five seconds and streams devices', () => {
    render(<App />);
    expect(screen.queryByRole('button', { name: 'Search devices' })).toBeNull();

    act(() => vi.advanceTimersByTime(5_000));
    fireEvent.click(screen.getByRole('button', { name: 'Search devices' }));

    const source = MockEventSource.instances[0];
    expect(source.url).toBe('http://127.0.0.1:8765/search');

    act(() => source.emit('device', { id: 'watch-1', name: 'Nearby Watch', rssi: -42 }));
    expect(screen.getByText('Nearby Watch')).toBeTruthy();
    expect(screen.getByText('-42 dBm')).toBeTruthy();

    act(() => source.emit('complete', { device_count: 1, duration_seconds: 60 }));
    expect(screen.getByRole('button', { name: 'Search again' })).toBeTruthy();
    expect(source.close).toHaveBeenCalled();
  });

  it('shows a useful error when the backend is unavailable', () => {
    render(<App />);
    act(() => vi.advanceTimersByTime(5_000));
    fireEvent.click(screen.getByRole('button', { name: 'Search devices' }));

    const source = MockEventSource.instances[0];
    act(() => source.onerror?.(new Event('error')));

    expect(screen.getByRole('alert').textContent).toContain('Cannot reach the WatchForge backend');
    expect(source.close).toHaveBeenCalled();
  });
});
