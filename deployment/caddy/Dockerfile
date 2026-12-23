# Caddy (HTTPS, reverse proxy) with the built Quasar website. Build from the repository root:
#   docker build -f deployment/caddy/Dockerfile -t medicalpractice-caddy .
FROM node:24.24.0-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS site
WORKDIR /build
COPY package.json package-lock.json ./
COPY e2e/package.json e2e/package.json
COPY frontend/ frontend/
# Bundled fallback texts (used when the texts API is unreachable).
COPY i18n/ i18n/
RUN npm ci --workspace frontend --include-workspace-root --no-audit --no-fund
# Real API mode: the website talks to Django under /api/ on the same domain.
ENV MEDICALPRACTICE_API=http
RUN npm run build --workspace frontend

FROM caddy:2.11.9@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7
COPY deployment/caddy/Caddyfile /etc/caddy/Caddyfile
COPY --from=site /build/frontend/dist/spa /srv/site
