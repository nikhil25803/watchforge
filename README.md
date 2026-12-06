<img width="1470" height="203" alt="image" src="https://github.com/user-attachments/assets/38b5f64a-aeca-4dd6-99cc-3ffca44f87b0" />

<br>

[![Tests](https://github.com/nikhil25803/watchforge/actions/workflows/test.yml/badge.svg)](https://github.com/nikhil25803/watchforge/actions/workflows/test.yml)
[![Build](https://github.com/nikhil25803/watchforge/actions/workflows/build.yml/badge.svg)](https://github.com/nikhil25803/watchforge/actions/workflows/build.yml)
[![Docker](https://github.com/nikhil25803/watchforge/actions/workflows/docker.yml/badge.svg)](https://github.com/nikhil25803/watchforge/actions/workflows/docker.yml)
[![Electron 45](https://img.shields.io/badge/Electron-45-47848F?logo=electron&logoColor=white)](https://www.electronjs.org/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MIT License](https://img.shields.io/badge/License-MIT-7B2CBF)](LICENSE)

Connect. Create. Customize.

WatchForge is a learning-focused desktop project for discovering and eventually communicating with Bluetooth-enabled watches. It combines an Electron and React desktop interface with a local Python API built with FastAPI and Bleak.

The current milestone discovers nearby Bluetooth Low Energy (BLE) advertisers, connects to a selected device, and displays its basic connection details. Pairing, music transfer, watchface management, and device-specific protocols will be added later.

## What works today

- A monochrome Electron desktop application with a five-second welcome transition
- A **Search devices** action that scans for 60 seconds
- Live device results delivered with Server-Sent Events (SSE)
- Click-to-connect device results and a collapsible dashboard
- Device name, platform-specific identifier, signal strength, and GATT service count
- A FastAPI backend powered by Bleak
- Native Make commands, reproducible Docker builds, and GitHub Actions CI
- Automated renderer and backend tests that do not require Bluetooth hardware

## Architecture

```mermaid
flowchart LR
    Person[User] --> UI[Electron + React UI]
    UI -->|EventSource: GET /search| API[FastAPI on 127.0.0.1:8765]
    UI -->|POST /connect and /disconnect| API
    API --> Scanner[Bleak scanner]
    API --> Client[Bleak client]
    Scanner --> OS[Operating-system Bluetooth API]
    Client --> OS
    OS --> Watches[Nearby BLE devices]
    Watches -->|Advertisements| OS
    API -->|device / complete / scan-error events| UI
```

In simple terms:

1. The desktop application opens and reveals the search button after five seconds.
2. Selecting the button opens one long-lived HTTP request to `GET /search`.
3. FastAPI asks Bleak to start a 60-second scan.
4. Bleak uses CoreBluetooth on macOS, WinRT on Windows, or BlueZ on Linux.
5. Every newly discovered device is sent to the UI immediately as an SSE event.
6. The UI updates its list without polling or refreshing the page.
7. The backend sends a final `complete` event and releases the Bluetooth scanner.
8. Selecting a result closes the scan and opens the device dashboard immediately.
9. The UI calls `POST /connect`; Bleak connects using the device returned by the scanner and discovers its GATT services.
10. Disconnect returns to search and releases the operating system's BLE connection.

## Repository layout

```text
watchforge/
├── .github/workflows/       # Test, build, and Docker CI
├── apps/desktop/           # Electron + React desktop application
├── packages/ui/            # Shared React components
├── backend/                # FastAPI, Bleak, and Python tests
├── docs/                   # Project documentation and artwork
├── CHANGELOG.md            # Notes for each published version
├── Makefile                # Developer command interface
├── compose.yaml            # Portable container setup
└── compose.ble-linux.yaml  # Linux BlueZ container override
```

## Requirements

- Git
- GNU Make on macOS or Linux
- [Node.js](https://nodejs.org/) 22.12 or newer
- [pnpm](https://pnpm.io/installation) 10
- [Python](https://www.python.org/downloads/) 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A BLE adapter with operating-system permission to scan
- Docker Desktop or Docker Engine only for the container workflows

Confirm each required native tool separately:

```bash
git --version
```

```bash
make --version
```

```bash
node --version
```

```bash
pnpm --version
```

```bash
python3 --version
```

```bash
uv --version
```

## Clone and install

Clone the repository:

```bash
git clone https://github.com/nikhil25803/watchforge.git
```

Enter the project directory:

```bash
cd watchforge
```

Install the locked JavaScript and Python dependencies:

```bash
make setup
```

The equivalent direct commands are:

```bash
pnpm install --frozen-lockfile
```

```bash
uv sync --project backend --locked
```

## Bluetooth permissions

Bluetooth access is controlled by the operating system, not by WatchForge.

### macOS

The first native scan may display a Bluetooth permission prompt for the terminal or Python process. Allow it under **System Settings → Privacy & Security → Bluetooth**. Restart the backend after changing the permission.

### Windows

Enable Bluetooth in Windows Settings and confirm the adapter is working in Device Manager. Bleak uses the Windows Runtime Bluetooth APIs.

### Linux

Install and start BlueZ, then ensure the current user may access the system Bluetooth service. Bleak communicates with BlueZ through the system D-Bus.

## Quick start with Make

Start the backend and UI in the background:

```bash
make run
```

`make run` waits for `GET /health` before reporting success. Combined logs are written to `.watchforge/watchforge.log`.

Follow the logs:

```bash
make logs
```

Stop both processes:

```bash
make stop
```

Run either process in the foreground when debugging it independently:

```bash
make run-backend
```

```bash
make run-ui
```

## Make command reference

| Command | Purpose |
| --- | --- |
| `make help` | Show every supported target |
| `make setup` | Install locked pnpm and uv dependencies |
| `make run` | Start UI and backend in the background |
| `make stop` | Stop processes created by `make run` |
| `make logs` | Follow combined development logs |
| `make format-ui` | Format desktop and shared UI code with Biome |
| `make format-backend` | Format backend code with Ruff |
| `make format` | Format both UI and backend code |
| `make lint-ui` | Check UI formatting and lint rules |
| `make lint-backend` | Check backend formatting and lint rules |
| `make lint` | Check both UI and backend code |
| `make run-ui` | Run Electron in the foreground |
| `make run-backend` | Run FastAPI in the foreground |
| `make test-ui` | Run renderer tests and TypeScript checks |
| `make test-backend` | Run Python tests |
| `make test` | Run both test suites |
| `make build-ui` | Package Electron for the current OS |
| `make build-backend` | Build the Python wheel and source archive |
| `make build` | Build UI and backend |
| `make docker-build-ui` | Build the Linux Electron artifact image |
| `make docker-build-backend` | Build the backend runtime image |
| `make docker-build` | Build both images |
| `make docker-export-ui` | Copy the container-built Linux UI to `dist/ui` |
| `make docker-up` | Start the Compose backend |
| `make docker-down` | Stop Compose services |

## Running without Make

Start the backend in one terminal:

```bash
uv run --project backend --locked watchforge-api
```

Start Electron in another terminal:

```bash
pnpm dev
```

The backend listens only on `http://127.0.0.1:8765` by default. Override its binding when necessary:

```bash
WATCHFORGE_HOST=0.0.0.0 WATCHFORGE_PORT=9000 uv run --project backend watchforge-api
```

## API documentation

FastAPI generates the API contract directly from the running application:

- Swagger UI: [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs)
- OpenAPI JSON: [http://127.0.0.1:8765/openapi.json](http://127.0.0.1:8765/openapi.json)

### `GET /health`

Checks whether the backend is ready.

```bash
curl http://127.0.0.1:8765/health
```

Response:

```json
{"status":"ok"}
```

### `GET /search`

Starts one 60-second BLE scan and returns `text/event-stream`. Only one scan can run at a time.

```bash
curl -N http://127.0.0.1:8765/search
```

A device event is emitted when a device is first seen. A second event may update an anonymous device after its name becomes available:

```text
event: device
data: {"id":"platform-specific-id","name":"Nearby Watch","rssi":-58}
```

Fields:

- `id`: opaque platform identifier; do not assume it is always a MAC address
- `name`: advertised device name or `null`
- `rssi`: received signal strength in dBm; values closer to zero are generally stronger

The successful terminal event is:

```text
event: complete
data: {"device_count":1,"duration_seconds":60}
```

When Bluetooth is unavailable or permission is denied:

```text
event: scan-error
data: {"code":"bluetooth_unavailable","message":"Bluetooth is unavailable or permission was denied."}
```

Starting another Bluetooth operation while a scan or connection is active returns HTTP `409`:

```json
{"detail":"Bluetooth is already in use."}
```

### `POST /connect`

Connects to a device from the latest search. Device IDs are opaque, so copy the exact `id` received from `GET /search`:

```bash
curl --request POST http://127.0.0.1:8765/connect \
  --header "Content-Type: application/json" \
  --data '{"device_id":"platform-specific-id"}'
```

Response:

```json
{
  "status": "connected",
  "device": {
    "id": "platform-specific-id",
    "name": "Nearby Watch",
    "rssi": -58,
    "service_count": 6
  }
}
```

The backend supports one connection at a time. A device that was not found by the latest search returns `404`; a busy adapter or existing connection returns `409`; an operating-system connection failure returns `503`.

### `POST /disconnect`

Disconnects the active device. The operation is safe when no device is connected.

```bash
curl --request POST http://127.0.0.1:8765/disconnect
```

Response:

```json
{"status":"disconnected"}
```

## Tests and native builds

Run all tests:

```bash
make test
```

Build both deliverables:

```bash
make build
```

Electron Forge writes the desktop package to `apps/desktop/out/`. uv writes the Python wheel and source distribution to `backend/dist/`.

The backend tests inject a fake scanner, so CI does not need Bluetooth hardware. A real adapter is still required to verify operating-system discovery and permissions.

## Docker

Docker serves two purposes here:

1. Reproduce the backend runtime in a small image.
2. Produce a Linux Electron package without running a desktop GUI in the container.

### Quick run with published images

Release images are published for Linux AMD64. Start the local API from GHCR:

```bash
docker run --rm --name watchforge-backend --platform linux/amd64 -p 127.0.0.1:8765:8765 ghcr.io/nikhil25803/watchforge-backend:latest
```

Open [http://127.0.0.1:8765/docs](http://127.0.0.1:8765/docs) to verify the backend. This portable container does not have access to native Bluetooth on Docker Desktop; use the native backend for BLE on macOS or Windows.

The UI image exports a packaged Linux Electron application instead of trying to open a desktop window inside Docker. Create an output directory:

```bash
mkdir -p dist/ui
```

Export the application:

```bash
docker run --rm --platform linux/amd64 -v "$PWD/dist/ui:/artifacts" ghcr.io/nikhil25803/watchforge-ui:latest
```

For reproducible downloads, replace `latest` with `v0.1.2` in either command.

The images must be public to use these commands without authentication. After the first release publishes each GHCR package, an owner must open its package settings and change its visibility to **Public**. GitHub does not allow a public package to be made private again.

### Build images locally

Build both images:

```bash
make docker-build
```

Start the containerized API:

```bash
make docker-up
```

Export the Linux Electron artifact:

```bash
make docker-export-ui
```

Stop Compose:

```bash
make docker-down
```

### BLE from Docker

The default Compose backend exposes API documentation and health checks, but Docker Desktop on macOS and Windows cannot directly use the host's native Bluetooth stack. Run the backend natively for real scanning on those platforms.

On a trusted Linux machine using BlueZ, the optional override shares the host network and read-only system D-Bus socket:

```bash
docker compose -f compose.yaml -f compose.ble-linux.yaml up --build backend
```

Review the override before running it. Sharing host resources gives the container more access than the portable Compose configuration.

## Continuous integration

GitHub Actions runs three independent workflows on pushes and pull requests to `main`:

- **Tests**: renderer tests and TypeScript checks in one job; mocked Python tests in another
- **Build**: Linux Electron package and Python wheel/source distribution, uploaded as workflow artifacts
- **Docker**: independent BuildKit validation of the UI and backend Dockerfiles without publishing images

Each workflow keeps UI and backend results separate, making failures easy to locate while allowing unrelated jobs to run in parallel.

The release workflow runs only for tags matching `v*.*.*`. It first verifies that the tagged commit belongs to `main` and that the tag matches every project version. Tests and native builds must then pass before it publishes these tags:

- `ghcr.io/nikhil25803/watchforge-ui:<git-tag>` and `:latest`
- `ghcr.io/nikhil25803/watchforge-backend:<git-tag>` and `:latest`

Pull requests and pushes to `main` continue to build the Dockerfiles without publishing images.

## Creating a release

Release `v0.1.2` only after its pull request is merged and all `main` checks pass.

Switch to `main`:

```bash
git switch main
```

Update it without creating a merge commit:

```bash
git pull --ff-only
```

Create the annotated tag:

```bash
git tag -a v0.1.2 -m "WatchForge v0.1.2"
```

Push only the tag:

```bash
git push origin v0.1.2
```

The tag starts the gated release workflow. See [CHANGELOG.md](CHANGELOG.md) for the release contents.

## Troubleshooting

### The search button says the backend is unavailable

Check backend health:

```bash
curl --fail http://127.0.0.1:8765/health
```

If `make run` was used, inspect its logs:

```bash
make logs
```

### Bluetooth is unavailable

Confirm Bluetooth is enabled, grant the platform permission described above, and restart the backend. Containerized scans on macOS and Windows are expected to fail; use the native backend.

### Bluetooth is already in use

Finish or disconnect the current operation before starting another search. The backend deliberately permits only one scan or connection at a time because adapter support for overlapping BLE operations differs by operating system.

### A stale Make process is reported

Stop the recorded process and restart:

```bash
make stop
```

```bash
make run
```

## Current limitations

- The Python backend must be started separately from packaged Electron builds.
- Connections do not pair or read device-specific characteristics yet.
- Connection status reflects the latest explicit connect or disconnect action; unexpected remote disconnects are not streamed to the UI yet.
- Device identifiers and permission behavior differ by operating system.
- Docker UI images build artifacts; they do not attempt to display Electron through X11.
- CI builds Linux desktop artifacts only.

## License

[MIT](LICENSE)
