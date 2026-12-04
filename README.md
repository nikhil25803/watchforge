# WatchForge

Connect. Create. Customize.

WatchForge is a desktop application for working with Bluetooth-enabled watches. The repository currently contains an Electron interface, a shared React UI package, and a Python command-line backend scaffold.

## Repository layout

```text
watchforge/
├── apps/
│   └── desktop/          # Electron + React desktop application
├── packages/
│   └── ui/               # Shared React components
├── backend/              # uv-managed Python package and CLI
└── docs/                 # Project documentation
```

Bluetooth, watch protocol, music transfer, and watchface support will be added as those features are implemented. The desktop application and Python backend currently run independently.

## Requirements

- [Node.js](https://nodejs.org/) 22.12 or newer
- [pnpm](https://pnpm.io/installation) 10
- [Python](https://www.python.org/downloads/) 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

Confirm that the required tools are available:

```bash
node --version
pnpm --version
python3 --version
uv --version
```

## Clone the repository

```bash
git clone https://github.com/nikhil25803/watchforge.git
cd watchforge
```

## Install dependencies

Run both commands from the repository root:

```bash
pnpm install
uv sync --project backend
```

This creates the JavaScript workspace dependencies and the Python virtual environment at `backend/.venv`.

## Run the desktop application

Start Electron in development mode with hot reload:

```bash
pnpm dev
```

Close the application window or press `Ctrl+C` in the terminal to stop it.

## Run the Python backend

In a separate terminal, run the current backend CLI:

```bash
uv run --project backend watchforge
```

Expected output:

```text
Hello from Watchforge!
```

## Check the project

Type-check the desktop application and shared UI package:

```bash
pnpm typecheck
```

## Create a local desktop build

Create a runnable application for your current operating system:

```bash
pnpm build
```

Electron Forge writes the result to `apps/desktop/out/`. `pnpm package` runs the same verified packaging workflow.

## License

[MIT](LICENSE)
