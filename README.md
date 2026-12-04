# WatchForge

![WatchForge neon banner](docs/asset/Futuristic%20WatchForge%20Neon%20Banner.png)

[![Electron 45](https://img.shields.io/badge/Electron-45-47848F?logo=electron&logoColor=white)](https://www.electronjs.org/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![pnpm 10](https://img.shields.io/badge/pnpm-10-F69220?logo=pnpm&logoColor=white)](https://pnpm.io/)
[![MIT License](https://img.shields.io/badge/License-MIT-7B2CBF)](LICENSE)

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
