# ADR 0005: Deployment with Docker Compose and Caddy on one server

Status: accepted (2026-12-22)

## Context

MedicalPractice serves one practice. It needs HTTPS, the Django API and admin, the static Quasar
website, periodic jobs (reminders, clean-ups) and nightly backups. Staff are not system
administrators; the setup must be simple to operate, update and roll back.

## Options

1. **Docker Compose on one VPS, Caddy in front** - automatic Let's Encrypt certificates, one small
   config file, static files and reverse proxy in one process.
2. Compose with nginx and certbot - more widespread, but two moving parts for certificates and more
   configuration to keep secure.
3. Kubernetes or a platform service - unnecessary for one practice; higher cost and complexity,
   and data location harder to control.

## Decision

Option 1. Two images built from this repository: `medicalpractice-django` (gunicorn, non-root, no
secrets) and `medicalpractice-caddy` (Caddy with the built website). PostgreSQL 16 and the backup
job use the official PostgreSQL image. Base images are pinned by version and digest; Python packages
are installed from `backend/requirements.lock` with hashes.

- Periodic jobs run in a `scheduler` container (a small loop in `notifications/scheduler.py`) rather
  than cron or a task queue: one process, logs to stdout, no extra packages.
- Migrations are an explicit deployment step, never run automatically on container start.
- Backups: `pg_dump` and a media archive with checksums every night; restore only into a new database.
- Content Security Policy is set in Caddy: strict for the website, with inline scripts allowed only
  for the admin (Wagtail needs them).
- Releases: images go to GHCR from a `vX.Y.Z` tag that matches `packaging/product.json`, only when
  `releaseEnabled` is true; servers use image digests.

## Consequences

- Updates are `pull`, `migrate`, `up -d`; rollback means switching back to the previous digests (and
  restoring the pre-update backup if migrations are not backwards compatible).
- The off-server, encrypted copy of the backups is described in ADR 0007; the storage provider and
  an external monitor are still to be chosen before production.
- Dependency lock files must be regenerated on Linux after a change in `requirements*.txt`; CI checks
  that they agree.
