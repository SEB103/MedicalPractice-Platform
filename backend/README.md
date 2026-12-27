# MedicalPractice backend

Django application of the practice website: API, practice admin, e-mails and periodic jobs. Before it is used with real patient data, the points in [`SECURITY.md`](../SECURITY.md) and [`deployment/README.md`](../deployment/README.md) must be settled. Never use real patient data in development or CI.

Stack: **Python 3.12, Django 5.2 LTS, Django REST Framework, Wagtail 7.4 LTS, PostgreSQL 16**.

## What exists

- Health endpoint: `GET /api/v1/health/` → `{"status":"ok"}` (public, no personal data).
- Wagtail admin at `/cms/` (requires authentication); Django admin at `/django-admin/`.
- Safe-by-default DRF permissions: authenticated unless an endpoint explicitly opts out.
- Real PostgreSQL integration tests (Wagtail tables and admin access), no SQLite fallback.
- GitHub workflow `.github/workflows/backend-ci.yml` runs the lock-file check, Ruff, `pip-audit`, Django checks, missing-migration detection, pytest and the OpenAPI comparison on pushes / PRs to `master`.

- Accounts and patients (phase 1): custom e-mail `User`, `Patient` record (website or practice-created), roles `Praxisleitung` / `Empfang`, manual linking of registrations to existing patients (see `docs/adr/0001`–`0003`).
- API under `/api/v1/`: `auth/csrf/`, `auth/register/`, `auth/login/`, `auth/logout/`, `auth/password-reset/`, `auth/password-reset/confirm/`, `me/`; OpenAPI at `/api/v1/schema/` and committed in `docs/api/openapi.yaml`.

- Schedule & booking (phase 2): services (`Terminart`), weekly hours, closures, special hours, booking rules (Wagtail setting `Terminregeln`); appointments with a PostgreSQL exclusion constraint against overlaps. API: `services/`, `practice/schedule/`, `availability/`, `appointments/` (+ `cancel/`, `reschedule/`) for approved patients. Fill a dev database with fictional services and hours: `python manage.py seed_demo_practice`.

- Practice admin in Wagtail (`/cms/`, phase 3): dashboard panel "Heute in der Praxis", menu "Terminanfragen", "Termine" (list with status/date filters, booking by phone, blocking time, confirm / decline / reschedule / cancel / no-show), "Patienten" (search, manual creation, record with visit history, possible-match hint, approve / link / reject / block), "Praxis-Einstellungen" (services, hours, closures, special hours) and the "Terminregeln" setting. Role `Empfang` sees patients and appointments only; `Praxisleitung` also settings and users; only superusers can grant administrator rights.

- Public website content (phase 4): Wagtail settings "Website-Inhalte" (texts, hero/portrait/gallery images, values, about sections), "Kontakt", "Erscheinungsbild" (palette), snippets "FAQ" and "Rechtliche Seiten", and per-service detail texts in "Terminarten". Public read-only `GET /api/v1/content/` (images as renditions with focal point). Empty fields keep the prototype texts in the frontend. Only `Praxisleitung` edits website content and images.

- Patient e-mails (`notifications/`): sent after the practice approves, links or rejects a registration and when it confirms, declines, cancels, reschedules or books an upcoming appointment. E-mail is not confidential, so messages contain only the decision, date and time — never names, the appointment type or the practice's explanation. They are sent directly after the database commit; if that fails, the decision stays saved and staff see a warning. Without `EMAIL_HOST`, development prints e-mails to the console; with Mailpit from `deployment/compose.dev.yml` (`EMAIL_HOST=127.0.0.1`, `EMAIL_PORT=1025`) read them at http://127.0.0.1:8025. Not included: automatic retries.

- Appointment reminders: `python manage.py send_appointment_reminders [--dry-run]` e-mails patients about confirmed appointments N days ahead (setting "Terminerinnerung (Tage vorher)" in "Terminregeln", default 1, 0 = off). Only between 08:00 and 20:00 local time, at most once per appointment (`reminder_sent_at`), not when the booking or confirmation came after the reminder moment, only to patients with a recorded consent (`reminders_enabled` and `reminders_consent_at`, off by default; change them only with `patients.services.set_reminders()`, which also logs who gave, recorded or withdrew it). Failed e-mails are retried on the next run; parallel runs do not send twice. On a server the scheduler runs it every 15 minutes.
- Mailbox and switches (`notifications.MessageSettings`, ADR 0008): `EMAIL_BACKEND` is always `notifications.mail.PracticeEmailBackend`; it sends through the mailbox entered in the admin (Google, Microsoft or any SMTP server with TLS) or, without one, through `SERVER_EMAIL_BACKEND` and `EMAIL_*`. The password is encrypted with a key derived from `DJANGO_SECRET_KEY`: after a key change list the old key in `SECRET_KEY_FALLBACKS` or enter the password again. A new mail server needs the password again. E-mails about decisions, to the waiting list and reminders can be switched off; account e-mails cannot.
- Call list (`notifications/calls.py`, `/cms/calls/`, permission `notifications.handle_calltask`): `CallTask` rows for decisions no e-mail told the patient about (switched off, failed, no confirmed address; not for bookings by staff), shown only while they match the status of the appointment. Reminder calls are not stored: they follow from confirmed appointments of patients with `phone_reminders_consent_at`, on the last day with consultation hours N days ahead, unless the patient gets a reminder e-mail; `Appointment.reminder_called_at` marks them as done. `tel:` and `sms:` links open the phone; nothing is sent by the server. `manage.py purge_calls` deletes finished entries after 30 days.
- Periodic jobs (`notifications/scheduler.py`, `manage.py run_scheduler`, container `scheduler` in `deployment/compose.prod.yml`): reminders and `notify_waitlist` every 15 minutes; every hour `check_system`; every night from 03:00 `purge_stale_registrations`, `purge_login_attempts`, `purge_expired_cache`, `purge_old_appointments` (only if a retention period is set), `purge_waitlist` and `purge_contact_messages`. Locally run the commands by hand.
- System status (`operations/`): `JobRun` holds the last success and error (type only) of every job, the backup, its copy outside the server, outgoing e-mail and the scheduler itself; `status.problems()` derives the current problems for the dashboard panel (Praxisleitung) and for `check_system`, which e-mails `ALERT_EMAIL` once per new and once per resolved problem (`SystemAlert`). `GET /api/v1/health/ready/` returns 503 without database or scheduler. With `DJANGO_DEBUG=1` a scheduler that never ran is not a problem.
- First visit (`cms.FirstVisit`, `cms/sample_forms.py`): hint text and an optional blank PDF form (Wagtail document, checked in `clean()`: `.pdf`, ≤ 5 MB) in `GET /api/v1/content/` as `first_visit`; `Patient.first_visit` is true for website registrations without a past confirmed appointment and adds the hint to `appointment_confirmed`/`appointment_booked` e-mails. Documents are served by Wagtail under `/documents/` — **the reverse proxy must forward `/documents/` to Django** like `/api/` and `/media/`. `python manage.py make_sample_anamnesis_form <file.pdf>` writes a fictional two-page sample form (no dependencies). The website never receives filled-in forms.
- Legal pages and retention (`cms/legal_templates.py`, `cms/checks.py`, `patients/retention.py`): migration `cms.0004` creates missing legal pages from templates (never overwrites). `manage.py check --deploy` reports `cms.E001` for a page without "Von der Praxis geprüft am" and `cms.E002` for remaining "[… ergänzen]" placeholders, plus `cms.E003`/`cms.E004` for missing practice names; `deployment/go-live.sh` runs these checks, and a public site (`SITE_PUBLIC=1`) that fails them shows a red warning to the Praxisleitung. The server itself always starts. `patients.services.privacy_notice()` stores `privacy_noticed_at` and `privacy_notice_version` ("datenschutz@<last change>") on registration and invitation — proof of information (Art. 5 Abs. 2 DSGVO), not a consent. `python manage.py purge_stale_registrations [--dry-run]` deletes website registrations without approval and without appointments: unconfirmed e-mail after 30 days, pending or rejected after 183 days; blocked, practice-created and approved records stay. The scheduler runs it every night. The texts are not legal advice; the practice completes and checks them.
- Login protection and sessions (`accounts/login_guard.py`, `accounts/backends.py`, `accounts/middleware.py`): `ThrottledModelBackend` refuses a login after 5 failures for the same account and client IP within 15 minutes, or 20 failures from one IP; attempts (`LoginAttempt`, keyed hash of the e-mail, IP, result, channel) feed the report "Berichte → Anmeldungen" (Praxisleitung) and are deleted after 90 days by `manage.py purge_login_attempts` (run every night by the scheduler). Behind a reverse proxy set `TRUSTED_PROXY_COUNT=1`. Staff sessions end after `STAFF_IDLE_TIMEOUT_MINUTES` (60) without activity and at browser close; patient sessions last `DJANGO_SESSION_AGE_HOURS` (12).
- Two-factor login (`accounts/two_factor.py`, ADR 0004): staff enter a TOTP code after the password (`/cms/2fa/setup/` on the first login with QR code and ten backup codes, then `/cms/2fa/verify/`). Praxisleitung resets it in "Benutzer"; `python manage.py reset_2fa <email>` for the technical administrator. For local development only, `STAFF_2FA_REQUIRED=0` (with `DJANGO_DEBUG=1`) skips it — e.g. for the demo logins from `seed_demo_accounts`. Tests switch it off except those marked `@pytest.mark.two_factor`.
- Server settings (`DJANGO_DEBUG=0`): secure cookies, `DJANGO_SSL_REDIRECT` (1), `DJANGO_HSTS_SECONDS` (3600; raise to 31536000 after HTTPS works), `DJANGO_HSTS_INCLUDE_SUBDOMAINS`/`DJANGO_HSTS_PRELOAD` (0), `DJANGO_CSRF_TRUSTED_ORIGINS` (e.g. `https://praxis.example.invalid`), `DJANGO_ADMIN_ENABLED` (0 on servers). Check with `manage.py check --deploy --fail-level WARNING`.
- Browser tests (`practice/management/commands/e2e_reset.py`): `E2E=1 POSTGRES_DB=medicalpractice_e2e python manage.py e2e_reset` drops and recreates that database, migrates and seeds a fictional practice (service "Beratung", hours 08–18 every day, 30 days bookable, staff `praxis.e2e@` / `empfang.e2e@example.invalid`, approved patients `jana.e2e@` with a confirmed appointment tomorrow and `ben.e2e@`, the sample questionnaire). It refuses to run without `E2E=1` or when the database name does not end in `_e2e`. The passwords are test-only constants. Never change `settings.DATABASES` inside a pytest test: the test runner drops the database named there at the end of the session.
- Live notifications for staff (`notifications/live.py`, `notifications/wagtail_hooks.py`): menu counters for open requests and pending registrations, the "Neuigkeiten" page (patient-side log entries `appointments.request`, `appointments.patient_cancel`, `patients.register`; "new" = since the user last opened it, `NewsSeen`), and `admin-live.js`, which polls the staff-only `/cms/notifications/counts/` every 60 s to update counters, tab title and app badge and to show desktop pop-ups. Pop-ups and the tab title contain only the kind of event, never names. `/cms-app/manifest.webmanifest` and `/cms-app/sw.js` are public and data-free; the service worker has no fetch handler and caches nothing, so no patient data is stored by the browser. Pop-ups need the admin open in a browser tab or as the installed app.
- Patient self-service (`accounts/api.py`, `accounts/mail.py`): password change (`POST /api/v1/me/password/`, keeps the current session, ends others via the session auth hash, sends a notice), e-mail confirmation (`User.email_verified_at`, one-time token valid `PASSWORD_RESET_TIMEOUT` = 3 days, sent on registration and on request) and account deletion (`POST /api/v1/me/delete/` with the password; refused for staff). `notifications.services.recipient()` returns no address for unconfirmed accounts, so decision e-mails and reminders are skipped and staff are warned. `patients.services.delete_own_account` cancels open requests and future appointments (logged as `appointments.patient_cancel`), deletes never-approved registrations completely and otherwise keeps the record with the log entry `patients.account_deleted` (shown in "Neuigkeiten"). Not included: self-service data export.
- Changing the e-mail address: `POST /api/v1/auth/email/change/` (signed in, with the password; 202 also when the address is taken, then without an e-mail) sends a link to the new address; `POST /api/v1/auth/email/confirm/` applies it to `User.email` and `Patient.email`, logs `patients.email_changed` and tells the old address. The signed token (`accounts/tokens.py`, 24 hours, no table) is bound to the current address, its confirmation time and the password hash, so it works once and stops working after a password change. Refused for staff.
- Admin week calendar (`appointments/calendar.py`, `/cms/calendar/?week=YYYY-MM-DD`): positions blocks by local clock time (DST-safe); free time = consultation windows minus active appointments including the pause, from now on, only gaps that fit the shortest active service; "frei" links open the booking form with `?start=`. View only: no drag and drop.
- Admin branding: `PRACTICE_NAME` (env) names the admin, followed by "Verwaltung"/"Administration" in the language of the staff member; logo and title via template overrides in `cms/templates/wagtailadmin/`; the accent colour comes from `cms.Appearance` (`cms/admin_branding.py`).
- Free time rules (`appointments/availability.py`, `ScheduleData`): closure, then special hours, then public holiday (`practice/holidays.py`, calculated for `ScheduleSettings.federal_state`; empty = off), then weekly hours; appointments and `RecurringBlock` rules take time out. Holidays and recurring blocks are rules, no calendar entries are created, and booked appointments never change; `appointments/conflicts.py` lists the affected ones after saving. A change of a holiday law needs a change of `practice/holidays.py`.
- Free times for staff (`GET /cms/appointments/slots/?service=&day=&exclude=`, permission `change_appointment`): `availability.staff_slots` uses the same rules as for patients, but includes later today and has no booking horizon. `appointments/widgets.py` and `static/appointments/slot-picker.js` show them above the start field, which stays editable and works without JavaScript. `services.undo_no_show` returns a no-show to confirmed unless the time was given to another entry.
- Moving by patients (`appointments/services.py`): a confirmed appointment stays confirmed and keeps its time; the new time is a request with `replaces`. Confirming it cancels the old appointment in the same transaction; declining or withdrawing keeps it (e-mails name its date). A new move supersedes the open one, cancelling the old appointment withdraws it, and an appointment that has passed is never changed. The API shows the open move as `pending_move: {id, start} | null`. Moving an unconfirmed request replaces it at once.
- Waiting list (`waitlist/`): approved patients join for an appointment type and a period (`/api/v1/waitlist/`, at most 3 current entries, up to 365 days ahead). `manage.py notify_waitlist` (scheduler, every 15 minutes, 08:00–20:00) looks for free times and e-mails the oldest entries first. Rule: people told in the last 4 hours about an overlapping period of the same type count as still deciding, and never more are told than can be seen at the free times (overlapping start times are one place). Nothing is reserved. `known_starts` holds the times the website already showed when the patient joined or chose "wait further"; they are not reported. Failed e-mails are retried on the next run. Entries go when the patient is blocked, erased or deletes the account, and 30 days after their period (`manage.py purge_waitlist`).
- Search engines (`cms/search_engines.py`): `/robots.txt` and `/sitemap.xml` follow `SITE_PUBLIC`; `PAGES` lists the pages with a `descriptionKey` in `frontend/src/router/routes.ts` (a test compares both). Links to the website are built with `config.site.site_url`.
- Statistics (`appointments/statistics.py`, "Berichte → Statistik", permission `view_statistics`): totals per month and appointment type, also as CSV. `Appointment.booked_online` keeps how an appointment was first booked and `Appointment.moved` marks the old time of a moved one; both are set in `appointments/services.py`, so every new way to move an appointment must set them, too.
- Contact form (`contact/`): `POST /api/v1/contact/` stores a `ContactMessage` (name, topic, phone or e-mail, text up to 2000 characters; topic `prescription` = call back, needs a phone number and no text). Off by default (`ContactSettings`, then 404); it can only be switched on when the reviewed Datenschutzerklärung mentions a "Kontaktformular". `form_enabled` in `GET /api/v1/content/` shows the form on the website. CSRF, 5 valid messages per hour and client address (`API_CONTACT_THROTTLE_RATE`), no external CAPTCHA: the field `website` is a trap, a filled one is answered with 202 and not stored. The e-mail to `PracticeContact.email` says only that there is a message; name and text never reach e-mails or logs. Staff read messages and mark them as done (`handle_contactmessage`), only Praxisleitung deletes; nobody can add or edit. `manage.py purge_contact_messages` deletes them 90 days (setting) after they were marked as done; open ones stay. Messages are not linked to patient records.
- Calendar files (`notifications/ics.py`, RFC 5545 without extra dependency): `METHOD:PUBLISH` for confirmed/booked/rescheduled/reminder e-mails, `METHOD:CANCEL` for cancellations and for declined moves whose old appointment is cancelled; UID `appointment-<first pk of the replaces chain>@<frontend host>`, `SEQUENCE` = send time, times in UTC, location and phone from CMS "Kontakt". Same file via `GET /api/v1/appointments/{id}/calendar/`.
- Invitations (`patients/invitations.py`): signed `TimestampSigner` token bound to patient, `invited_at` and e-mail (7 days); valid only for approved, practice-created records without an account; accepting creates the user with `email_verified_at`, links it (`account_linked_at`) and logs `patients.invitation_accepted`.

Not decided yet: hosting and mail provider. The static Quasar demo uses fictional local data and needs no backend.

**Custom user model:** databases created before phase 1 must be recreated (development data only): `docker compose -f deployment/compose.dev.yml down -v`, then `up -d` and `migrate`.

Create the doctor account and set its password:

```powershell
python manage.py create_practice_owner --email dr.linden@example.invalid --first-name Anna --last-name Linden
python manage.py changepassword dr.linden@example.invalid
```

After API changes regenerate the schema: `python manage.py spectacular --validate --file ../docs/api/openapi.yaml`.

## Start locally on Windows (PowerShell)

Prerequisites: a Docker engine with Compose (Rancher Desktop with the moby engine, or Docker Desktop); Python 3.12.

From the product repository root:

```powershell
docker compose -f deployment/compose.dev.yml up -d
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
$env:DJANGO_DEBUG = "1"
$env:POSTGRES_PASSWORD = "local-dev-only"
$env:EMAIL_HOST = "127.0.0.1"
$env:EMAIL_PORT = "1025"
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Then visit http://127.0.0.1:8000/api/v1/health/ or http://127.0.0.1:8000/cms/.

To test locally (with PostgreSQL container running):

```powershell
ruff check .
ruff format --check .
python -m pytest -q
python manage.py check
python manage.py makemigrations --check --dry-run
```

Django makes a temporary test database for pytest. In CI all credentials and database data are disposable. `DJANGO_DEBUG=1` enables a **development-only** fallback signing secret. In all other modes, `DJANGO_SECRET_KEY` must be supplied from a secret store. Never expose the development PostgreSQL port beyond localhost or reuse development credentials for a public deployment.

## Dependency lock files

`requirements.txt` and `requirements-dev.txt` hold the pinned direct dependencies; local development
installs them on any OS. Docker images and CI install `requirements.lock` / `requirements-dev.lock`:
every package with its hashes, generated on Linux. After changing a pin, regenerate both (PowerShell,
from `backend/`, with Rancher Desktop or another Docker engine running):

```powershell
docker run --rm -v "${PWD}:/src" -w /src python:3.12.16-slim sh -c "pip install -q pip-tools==7.7.0 && pip-compile -q --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url -o requirements.lock requirements.txt && pip-compile -q --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url -o requirements-dev.lock requirements-dev.txt"
```

CI fails while a pin in `requirements*.txt` and its lock file disagree (`scripts/check_requirements_lock.py`).
