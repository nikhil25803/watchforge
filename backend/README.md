# WatchForge backend

The uv-managed local API for WatchForge. It uses FastAPI and Bleak to discover nearby Bluetooth Low Energy devices and maintain one selected connection.

```bash
uv sync --project backend
uv run --project backend watchforge-api
```

The server listens on `http://127.0.0.1:8765`. Stream a 60-second scan with:

```bash
curl -N http://127.0.0.1:8765/search
```

After copying a device ID from the stream, connect and disconnect with:

```bash
curl --request POST http://127.0.0.1:8765/connect \
  --header "Content-Type: application/json" \
  --data '{"device_id":"platform-specific-id"}'
```

```bash
curl --request POST http://127.0.0.1:8765/disconnect
```

Interactive Swagger documentation is available at `http://127.0.0.1:8765/docs` while the backend is running.
