# Caddy (HTTPS, reverse proxy) with the built Quasar website. Build from the repository root:
#   docker build -f deployment/caddy/Dockerfile -t medicalpractice-caddy .
FROM node:26.15.1-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214 AS site
WORKDIR /build
COPY package.json package-lock.json ./
COPY e2e/package.json e2e/package.json
COPY frontend/ frontend/
RUN npm ci --workspace frontend --include-workspace-root --no-audit --no-fund
# Real API mode: the website talks to Django under /api/ on the same domain.
ENV MEDICALPRACTICE_API=http
RUN npm run build --workspace frontend

FROM caddy:2.11.9@sha256:ba5419d52b77fc3e52d78418342ed27f009d9d36dbae790d12a5dfbbde1b4ab7
COPY deployment/caddy/Caddyfile /etc/caddy/Caddyfile
COPY --from=site /build/frontend/dist/spa /srv/site
