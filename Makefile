SHELL := /bin/sh

STATE_DIR := .watchforge
PID_FILE := $(STATE_DIR)/watchforge.pid
LOG_FILE := $(STATE_DIR)/watchforge.log
BACKEND_URL := http://127.0.0.1:8765/health

.PHONY: help setup run run-ui run-backend stop logs format format-ui format-backend \
	lint lint-ui lint-backend test test-ui test-backend \
	build build-ui build-backend docker-build docker-build-ui \
	docker-build-backend docker-export-ui docker-up docker-down

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*## "; printf "WatchForge commands:\n\n"} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-24s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Install locked UI and backend dependencies
	pnpm install --frozen-lockfile
	uv sync --project backend --locked

run-ui: ## Run the Electron UI in the foreground
	pnpm dev

run-backend: ## Run the FastAPI backend in the foreground
	uv run --project backend --locked watchforge-api

run: ## Start the UI and backend in the background
	@set -eu; \
	mkdir -p $(STATE_DIR); \
	if [ -f $(PID_FILE) ] && kill -0 "$$(cat $(PID_FILE))" 2>/dev/null; then \
		echo "WatchForge is already running (PID $$(cat $(PID_FILE)))."; \
		exit 0; \
	fi; \
	rm -f $(PID_FILE); \
	nohup pnpm exec concurrently -k --success first --names backend,ui \
		"uv run --project backend --locked watchforge-api" \
		"pnpm dev" >$(LOG_FILE) 2>&1 & \
	pid=$$!; \
	echo "$$pid" >$(PID_FILE); \
	attempt=0; \
	until curl --silent --fail $(BACKEND_URL) >/dev/null 2>&1; do \
		attempt=$$((attempt + 1)); \
		if ! kill -0 "$$pid" 2>/dev/null || [ "$$attempt" -ge 30 ]; then \
			kill "$$pid" 2>/dev/null || true; \
			rm -f $(PID_FILE); \
			echo "WatchForge failed to start. See $(LOG_FILE)."; \
			exit 1; \
		fi; \
		sleep 1; \
	done; \
	echo "WatchForge started (PID $$pid). Logs: $(LOG_FILE)"

stop: ## Stop processes started by make run
	@set -eu; \
	if [ ! -f $(PID_FILE) ]; then \
		echo "WatchForge is not running."; \
		exit 0; \
	fi; \
	pid=$$(cat $(PID_FILE)); \
	if kill -0 "$$pid" 2>/dev/null; then \
		kill "$$pid"; \
		attempt=0; \
		while kill -0 "$$pid" 2>/dev/null && [ "$$attempt" -lt 10 ]; do \
			attempt=$$((attempt + 1)); \
			sleep 1; \
		done; \
	fi; \
	rm -f $(PID_FILE); \
	echo "WatchForge stopped."

logs: ## Follow logs from make run
	@mkdir -p $(STATE_DIR)
	@touch $(LOG_FILE)
	tail -f $(LOG_FILE)

format-ui: ## Format UI and shared TypeScript code with Biome
	pnpm exec biome check --write apps/desktop packages/ui

format-backend: ## Format Python backend code with Ruff
	uv run --project backend --locked ruff format backend/src backend/tests
	uv run --project backend --locked ruff check --fix backend/src backend/tests

format: format-ui format-backend ## Format UI and backend code

lint-ui: ## Check UI and shared TypeScript code with Biome
	pnpm exec biome check apps/desktop packages/ui

lint-backend: ## Check Python backend code with Ruff
	uv run --project backend --locked ruff format --check backend/src backend/tests
	uv run --project backend --locked ruff check backend/src backend/tests

lint: lint-ui lint-backend ## Check UI and backend formatting and lint rules

test-ui: ## Run renderer tests and TypeScript checks
	pnpm --filter @watchforge/desktop run test
	pnpm typecheck

test-backend: ## Run backend tests
	uv run --project backend --locked pytest backend/tests -q

test: test-ui test-backend ## Run all tests

build-ui: ## Package the Electron application for the current OS
	pnpm build

build-backend: ## Build the Python wheel and source distribution
	uv build --project backend

build: build-ui build-backend ## Build UI and backend artifacts

docker-build-ui: ## Build the Linux Electron artifact image
	docker build --file apps/desktop/Dockerfile --tag watchforge-ui-build:local .

docker-build-backend: ## Build the backend runtime image
	docker build --file backend/Dockerfile --tag watchforge-backend:local .

docker-build: docker-build-ui docker-build-backend ## Build both Docker images

docker-export-ui: ## Export the container-built Linux UI to dist/ui
	docker compose --profile build run --rm ui-build

docker-up: ## Start the containerized backend
	docker compose up --detach backend

docker-down: ## Stop Compose services
	docker compose down
