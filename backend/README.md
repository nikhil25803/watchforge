# WatchForge backend

The uv-managed local API for WatchForge. It uses FastAPI and Bleak to stream nearby Bluetooth Low Energy devices to the Electron application.

```bash
uv sync --project backend
uv run --project backend watchforge-api
```

The server listens on `http://127.0.0.1:8765`. Stream a 60-second scan with:

```bash
curl -N http://127.0.0.1:8765/search
```
