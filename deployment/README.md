# Deployment

One practice, one server: Docker Compose with Caddy (HTTPS), Django (gunicorn), a scheduler,
PostgreSQL and a nightly backup (ADR 0005). Files in this folder:

| File | Purpose |
|------|---------|
| `compose.dev.yml` | Local development only: PostgreSQL and Mailpit. |
| `compose.prod.yml` | Server stack: `caddy`, `django`, `scheduler`, `postgres`, `backup`. |
| `.env.prod.example` | All server settings with placeholders. Copy to `.env.prod` on the server; never commit it. |
| `caddy/` | Caddy image with the built website, security headers and the access-log filter. |
| `backup/backup.sh`, `backup/restore.sh` | Nightly backup; restore into a new database. |
| `backup/offsite.sh` | Encrypted copy of the backups outside the server (restic, ADR 0007). |
| `go-live.sh` | Checks whether the practice is ready for patients and search engines; changes nothing. |
| `backup/test-backup.sh`, `backup/test-offsite.sh` | Tests of both scripts in throw-away containers (run in CI). |
| `smoke.sh` | Checks a running stack (health, headers, hidden admin, cookies). |

Before a real patient-facing start: data protection impact assessment, data processing agreements
(AVV) with the hosting and mail providers, an encrypted off-server copy of the backups, a
tested restore and an external monitor (see `SECURITY.md`).

## What runs where

- One domain serves everything: website `/`, API `/api/`, admin `/cms/`, files `/static/`, `/media/`.
  Documents are only delivered by Django under `/documents/` (collections may be private).
- Only Caddy publishes ports (80, 443). PostgreSQL and Django are reachable only inside the Docker network.
- Images contain no secrets; settings come from `.env.prod`. Django runs as a non-root user.
- Logs go to stdout and are rotated by Docker (5 x 10 MB per container): `docker compose ... logs django`.
  The access log keeps no request headers and drops the `token`/`uid` of invitation links.
- `scheduler` sends appointment reminders every 15 minutes and runs the nightly clean-ups from 03:00:
  `purge_stale_registrations`, `purge_login_attempts`, `purge_expired_cache` (rate-limit counters) and
  `purge_old_appointments` (only if a retention period is set in "Terminregeln"). The list is in
  `backend/notifications/scheduler.py`. Every hour it checks backup, jobs and outgoing mail and reports
  new and resolved problems to `ALERT_EMAIL`; for this it can read `BACKUP_DIR`, but not write to it.
- `GET /api/v1/health/ready/` answers 200 while the database works and the scheduler has reported within
  5 minutes, otherwise 503. Let an external monitor watch it: a server that is down sends no e-mail.
- `backup` writes `database.dump`, `media.tar.gz` and `SHA256SUMS` to `BACKUP_DIR/YYYY-MM-DD/`
  every night after `BACKUP_AT` and keeps `BACKUP_KEEP_DAYS` days. The dump is checked before it
  replaces an older one, old folders are only removed after a success, and a failed backup is tried
  again every 10 minutes. `BACKUP_DIR/status.json` holds the UTC time of the last success and the
  last error; failures also appear as `backup FAILED` in `docker compose ... logs backup`.

## First installation

Commands run from the repository root on the server; `C` stands for
`docker compose --env-file deployment/.env.prod -f deployment/compose.prod.yml`.

1. Point the domain's DNS to the server; open ports 80 and 443 only.
2. `cp deployment/.env.prod.example deployment/.env.prod`, fill in every value
   (`python3 -c "import secrets; print(secrets.token_urlsafe(50))"` for secrets), `chmod 600` it.
3. `$C build` (or set `DJANGO_IMAGE`/`CADDY_IMAGE` to published images, below).
4. `$C run --rm django python manage.py migrate` - migrations are always an explicit step.
5. `$C up -d`, then `sh deployment/smoke.sh https://<domain>`.
6. `$C exec django python manage.py createsuperuser` for the technical administrator, then create
   the practice accounts in the admin. Every staff member sets up two-factor login at first sign-in.
7. When the practice has finished its setup: `sh deployment/go-live.sh`. It reports unreviewed legal pages
   and missing names; on "READY" set `SITE_PUBLIC=1`, `$C up -d` and
   `SITE_PUBLIC=1 sh deployment/smoke.sh https://<domain>`. Until then Caddy sends `X-Robots-Tag: noindex`.
8. Raise `DJANGO_HSTS_SECONDS` to `31536000` once HTTPS has worked for a few days, then `$C up -d`.

## Updates and rollback

Published images (release workflow, `ghcr.io/<owner>/medicalpractice-django|caddy`) are deployed by
digest, never by a moving tag:

1. Write the new digests into `.env.prod` (`DJANGO_IMAGE=ghcr.io/...@sha256:...`, same for `CADDY_IMAGE`)
   and keep the previous lines commented out.
2. `$C exec backup sh /scripts/backup.sh once` - a fresh backup before every update.
3. `$C pull`, `$C run --rm django python manage.py migrate`, `$C up -d`, `smoke.sh`.
4. Rollback: restore the previous digests and `$C up -d`. If the new version ran migrations that the
   old code cannot use, restore the backup from step 2 (next section) instead of downgrading in place.

## Copy outside the server

`offsite` copies every finished backup, encrypted, to an S3 or SFTP storage and keeps 14 daily, 8 weekly
and 6 monthly copies. It is off until it is set up:

1. Choose a storage **in the EU at another provider** than the server and sign a data processing
   agreement (AVV). Switch on versioning or object lock there if available: it protects the copies
   from somebody who took over the server.
2. In `.env.prod` set `COMPOSE_PROFILES=offsite`, `RESTIC_REPOSITORY`, a new random `RESTIC_PASSWORD`
   and the access data. For SFTP put `id_ed25519` and `known_hosts` into `OFFSITE_SSH_DIR`
   (`chown root`, `chmod 600`).
3. **Store `RESTIC_PASSWORD`, `RESTIC_REPOSITORY` and the access data outside the server**, for example in
   the practice's password manager and on paper in a safe. If the server is lost and the password
   was only there, the copy is worthless.
4. `$C run --rm offsite init` once, `$C up -d`, then `$C exec offsite sh /scripts/offsite.sh once`.
5. Name the period (6 months) under "Speicherdauer" in the Datenschutzerklärung: erased patients remain
   in the copies until these expire.

`$C exec offsite sh /scripts/offsite.sh list` shows the copies, `check` verifies them including a sample of
the data; run it once a month. A failed or missing copy is reported to `ALERT_EMAIL`.

To restore, also on a new server with the values from step 3 in `.env.prod`:

```sh
$C run --rm offsite restore            # newest copy; or: restore <snapshot id from "list">
$C exec backup sh /scripts/restore.sh /backups/offsite/restored/backups/2027-01-11 medicalpractice_restore
```

Then continue as below and delete `BACKUP_DIR/offsite/restored/`: it holds readable patient data.

## Restore

`restore.sh` restores into a **new** database and refuses an existing name:

```sh
$C exec backup sh /scripts/restore.sh /backups/2027-01-11 medicalpractice_restore
```

Check the restored data (for example with `$C exec postgres psql -U <user> -d medicalpractice_restore`),
then set `POSTGRES_DB=medicalpractice_restore` in `.env.prod` and `$C up -d`. To restore uploaded
files as well, run the script with `--media` in a one-off container with the media volume mounted
writable. Test a restore after the first week of operation and after every major update.

## Local test of the server stack

Uses Caddy's local certificate authority on `localhost` and fictional data only:

```sh
cp deployment/.env.prod.example deployment/.env.prod.local
# set SITE_DOMAIN=localhost, DJANGO_ALLOWED_HOSTS=localhost,
# DJANGO_CSRF_TRUSTED_ORIGINS=https://localhost:8443, HTTP_PORT=8080, HTTPS_PORT=8443,
# MP_ENV_FILE=.env.prod.local and random secrets
docker compose --env-file deployment/.env.prod.local -f deployment/compose.prod.yml up -d --build
docker compose --env-file deployment/.env.prod.local -f deployment/compose.prod.yml run --rm django python manage.py migrate
sh deployment/smoke.sh https://localhost:8443 -k
```

The "Deployment images" workflow runs the same stack, the smoke test and a backup/restore on every
pull request.
