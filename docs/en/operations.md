# Operations

[Documentation](README.md) · [Deutsch](../de/operations.md)

For the technical administrator. The exact commands are in
[`deployment/README.md`](../../deployment/README.md); this page explains what to do when.

## Before the first patient

- Data protection impact assessment and records of processing (DSGVO).
- Data processing agreements (AVV) with hosting and mail providers.
- Legal pages completed and marked as reviewed in the administration; until then
  `deployment/go-live.sh` says "NOT READY" and search engines stay out (`SITE_PUBLIC=0`). The server
  itself starts with unfinished texts, because the practice completes them in the administration.
- An encrypted copy of the backups outside the server, and one tested restore.
- The retention period for past appointments decided after legal review (empty = keep).

## Installation

One server with Docker Compose, a domain and ports 80 and 443. In short:

1. Copy `deployment/.env.prod.example` to `deployment/.env.prod` and fill in every value (secrets,
   domain, mail server). Never commit this file.
2. Build or pull the images, run `migrate` as an explicit step, start the stack, run `smoke.sh`.
3. Create the technical administrator with `createsuperuser`; create the practice accounts in the
   administration. Every staff member sets up two-factor login at the first sign-in.
4. After a few days of working HTTPS, raise `DJANGO_HSTS_SECONDS`.

The practice then works through "Einrichtung der Praxis" on the admin home page (see the
[practice guide](practice-guide.md)).

## Opening to patients

1. Every point of "Einrichtung der Praxis" is done and `PRACTICE_NAME` holds the real name.
2. `sh deployment/go-live.sh` checks this and ends with "READY".
3. Set `SITE_PUBLIC=1` and restart: only now may search engines index the website.

If a legal text becomes incomplete later, the website keeps running; the Praxisleitung sees a red
warning on the administration home page.

## What runs by itself

| Service | Task |
|---------|------|
| `caddy` | HTTPS certificates, website files, security headers |
| `django` | API and administration (gunicorn) |
| `scheduler` | Reminders every 15 minutes; nightly clean-ups: stale registrations, old login attempts, expired rate-limit counters, past appointments (only if a retention period is set) |
| `backup` | Nightly `database.dump`, `media.tar.gz`, `SHA256SUMS` in a dated folder; keeps `BACKUP_KEEP_DAYS` days |
| `postgres` | Database, reachable only inside the Docker network |

Logs go to Docker's log driver and are rotated; they contain no request headers and no invitation
tokens.

## Updates

1. Read the [CHANGELOG](../../CHANGELOG.md) for the new version.
2. Put the new image digests into `.env.prod` and keep the old ones as a comment.
3. Take a fresh backup.
4. Pull, `migrate`, start, `smoke.sh`.
5. After the update, interface texts from the new catalog are loaded automatically; texts the
   practice changed are kept.

## Rollback

Restore the previous image digests and start again. If the new version changed the database in a
way the old version cannot use, restore the backup taken before the update into a new database
instead of downgrading in place.

## Restore

`restore.sh` only restores into a **new** database and refuses an existing one. Check the restored
data, then point `POSTGRES_DB` to it and restart. Test a restore after the first week of operation
and after every major update.

## Accounts and access

- Lost second factor: Praxisleitung uses "2FA zurücksetzen" in "Benutzer"; the technical
  administrator can run `manage.py reset_2fa <email>`.
- Repeated failed logins are blocked for a while per account and address; Praxisleitung sees them in
  "Berichte → Anmeldungen".
- Django's own admin (`/django-admin/`) is off on servers unless `DJANGO_ADMIN_ENABLED=1`.

## Local development

See the [README](../../README.md#run-locally-from-vs-code-one-click): VS Code launch entries,
PostgreSQL and Mailpit via `deployment/compose.dev.yml`, fictional demo data only.
