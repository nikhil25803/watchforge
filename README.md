# Watchforge

Connect. Create. Customize.

Watchforge is a desktop application for working with Bluetooth-enabled watches. The repository currently contains the initial Electron interface, a shared React UI package, and a Python command-line backend scaffold.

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

Bluetooth, watch protocol, music transfer, and watchface support will be added as those features are implemented.

## Prerequisites

- Node.js 22.12 or newer
- pnpm 10
- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)

## Setup

Install the JavaScript and Python environments from the repository root:

```bash
pnpm install
uv sync --project backend
```

## Development

Start the Electron application with hot reload:

```bash
pnpm dev
```

Run the Python CLI independently:

```bash
uv run --project backend watchforge
```

The desktop application and Python backend are intentionally not connected yet.

## Checks and local build

Check all TypeScript packages:

```bash
pnpm typecheck
```

Create a runnable Electron package for the current operating system:

```bash
pnpm build
```

`pnpm package` is an alias for the same verified local packaging workflow. Forge writes the result to `apps/desktop/out/`.

## License

[MIT](LICENSE)
