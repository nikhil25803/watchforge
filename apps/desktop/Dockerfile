# syntax=docker/dockerfile:1.7

FROM node:24-bookworm-slim AS builder

RUN npm install --global pnpm@10.18.0
WORKDIR /workspace

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
COPY apps/desktop/package.json ./apps/desktop/package.json
COPY packages/ui/package.json ./packages/ui/package.json
RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile

COPY apps/desktop ./apps/desktop
COPY packages/ui ./packages/ui
RUN pnpm typecheck && pnpm --filter @watchforge/desktop run build

FROM alpine:3.23
COPY --from=builder /workspace/apps/desktop/out /out
VOLUME ["/artifacts"]
CMD ["sh", "-c", "cp -R /out/. /artifacts/"]
