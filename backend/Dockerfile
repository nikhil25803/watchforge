# syntax=docker/dockerfile:1.7

FROM python:3.13-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy
WORKDIR /app

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
COPY backend/src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

FROM python:3.13-slim-bookworm

RUN useradd --create-home --uid 10001 watchforge
WORKDIR /app
COPY --from=builder --chown=watchforge:watchforge /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    WATCHFORGE_HOST=0.0.0.0 \
    WATCHFORGE_PORT=8765
USER watchforge
EXPOSE 8765

CMD ["watchforge-api"]
