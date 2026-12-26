# Security policy (pre-release)

The codebase is a working MVP that has not been approved for real patient data. Never enter real patient records, health information or credentials into issues, PRs, screenshots or test fixtures.

Report discovered vulnerabilities privately through GitHub Security Advisories once the repository is registered/configured. Do not assume future production deployment is safe because CI passes.

Real deployment requires authorization review, web security assessment, GDPR/DSGVO evaluation, backup/restore and hosting arrangements.

## Built-in protections

- Failed logins are limited per account and client address (`accounts/login_guard.py`); the practice sees staff logins under "Berichte → Anmeldungen". Set `TRUSTED_PROXY_COUNT` behind a reverse proxy, otherwise every request appears to come from the proxy.
- Staff log in with password and a code from an authenticator app (`accounts/two_factor.py`, ADR 0004); this cannot be switched off on a server.
- Staff sessions end after inactivity (`STAFF_IDLE_TIMEOUT_MINUTES`, default 60) and when the browser closes.
- Caddy sends a Content Security Policy (strict for the website, inline scripts only for the admin), `nosniff`, `Referrer-Policy` and `Permissions-Policy`, and hides `/media/documents/`; the admin contacts no third parties (`WAGTAIL_GRAVATAR_PROVIDER_URL = None`, no update check).
- Server images contain no secrets and run Django as a non-root user; Python packages are installed with hash checks from `backend/requirements.lock`; CI runs `pip-audit` and `npm audit`. A known, unfixed Pillow issue (CVE-2026-137940, `ImageMath`, not used here) is ignored in CI until Pillow ships a fix.
- Patient rights: data export (Art. 15/20) and erasure (Art. 17) in the patient record, Praxisleitung only and logged; an optional retention period deletes old appointments nightly (off by default, `appointments/retention.py`). Backups keep erased data until they expire (`BACKUP_KEEP_DAYS` on the server, up to 6 months in the copy outside it); mention this in the Datenschutzerklärung.
- Nightly backups with checksums; restore is tested in CI and goes into a new database only (`deployment/README.md`). An optional encrypted copy goes to a storage outside the server (restic, ADR 0007); switch it on before production.
- With `DJANGO_DEBUG=0` cookies are HTTPS-only, HTTP redirects to HTTPS and HSTS is sent; `/django-admin/` is disabled unless `DJANGO_ADMIN_ENABLED=1`. `manage.py check --deploy --fail-level WARNING` must pass before a deployment (deliberate exceptions are listed in `SILENCED_SYSTEM_CHECKS`).
