# Architecture

[Documentation](README.md) · [Deutsch](../de/architecture.md)

## Components

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| C[Caddy]
    C -->|/ static files| W[Quasar website]
    C -->|/api/ /cms/ /documents/| D[Django + DRF + Wagtail<br>gunicorn]
    D --> P[(PostgreSQL)]
    D -->|SMTP| M[Mail provider]
    S[Scheduler] --> P
    S -->|reminders| M
    K[Backup] --> P
```

- **Website** (`frontend/`): Vue 3, Quasar, TypeScript. A single-page application with
  one address per page (`/termine`); Caddy always answers with `index.html`, and the website sends older
  links with `/#/` on. Pages with a description (`descriptionKey` in `routes.ts`) may appear in search
  engines, all others carry `noindex`. It talks to Django only through the versioned REST API `/api/v1/`.
- **Backend** (`backend/`): Django owns all rules, permissions, appointments and data. Django REST
  Framework serves the API; Wagtail is the practice administration at `/cms/`.
- **Database**: PostgreSQL 16. Times are stored in UTC and shown in Europe/Berlin.
- **Server**: Docker Compose with Caddy (HTTPS), Django, scheduler, PostgreSQL and backup
  ([operations](operations.md), ADR 0005).

## Where the code lives

| Path | Responsibility |
|------|----------------|
| `backend/config/` | Settings, URLs, API error format, language of a request (`language.py`) |
| `backend/accounts/` | Login account (custom `User`), sessions, login limits, two-factor login for staff, roles (`roles.py`), staff login report |
| `backend/patients/` | Patient record, approval, invitation, data export and erasure, clean-up of stale registrations |
| `backend/appointments/` | Appointments, availability and free slots, booking rules (`services.py`), admin calendar, day list, retention |
| `backend/practice/` | Appointment types, consultation times, closures, appointment rules, setup checklist |
| `backend/cms/` | Website content and legal pages (German/English fields), content API, admin branding |
| `backend/notifications/` | E-mails to patients, calendar files (`.ics`), reminders, scheduler, live notifications for staff |
| `backend/operations/` | Results of periodic jobs, system status, alert e-mails, readiness endpoint |
| `backend/texts/` | Interface texts from the database, texts API, text editor, admin help and handbook |
| `backend/contact/` | Contact form of the website: messages, setting and "Nachrichten" in the admin |
| `backend/waitlist/` | Waiting list: entries of patients and e-mails about free times |
| `backend/locale/` | German translation of admin labels (`django.po`, compiled `django.mo`) |
| `i18n/catalog/` | Interface texts: `en.json` (source), `de.json` (translation) |
| `frontend/src/` | Pages, layouts, components, typed API services (`services/`), stores, help topics |
| `frontend/src/mocks/` | Fictional data for the static demo without backend |
| `docs/api/openapi.yaml` | Generated API contract; frontend types are generated from it |
| `e2e/` | Playwright browser tests |
| `deployment/` | Compose files, Caddy, backup scripts, smoke test |

## API

- All integration goes through `/api/v1/`; the API version is independent of the product version.
- Authentication: Django session cookie with CSRF protection; errors have one JSON format
  (ADR 0003).
- Every endpoint checks permissions on the server, including object ownership. Patients see only
  their own data; the website never trusts roles sent by the browser.
- The contract is generated with drf-spectacular:
  `python manage.py spectacular --validate --fail-on-warn --file ../docs/api/openapi.yaml`,
  then `npm run api:types` in `frontend/` updates `src/types/api-schema.d.ts`.
- The current schema is also served at `/api/v1/schema/`.

## Static demo

`MEDICALPRACTICE_API` selects the data source at build time: `http` uses the Django API, the default
`mock` uses fictional data in the browser. The GitHub Pages demo is a mock build
([`GITHUB_PAGES.md`](../GITHUB_PAGES.md)); it has no server, login or real appointments.

## Tests and CI

| Level | Tool | Where |
|-------|------|-------|
| Domain, API, permissions, admin | pytest + pytest-django against PostgreSQL | `backend/tests/` |
| Website units and components | Vitest | `frontend/tests/` |
| Types and style | vue-tsc, ESLint; Ruff for Python | `frontend/`, `backend/ruff.toml` |
| User journeys, accessibility | Playwright + axe | `e2e/tests/` |
| Server stack | Docker build, smoke test, backup/restore | `deployment/` |

GitHub Actions workflows (`.github/workflows/`): Django backend CI, Quasar CI and GitHub Pages,
E2E browser tests, Deployment images, Release images (publishes only from a `vX.Y.Z` tag that matches
`packaging/product.json`) and Product scaffold CI (structure and documentation links).

## Decisions

Architectural decisions are recorded in [`docs/adr/`](../adr/README.md), for example the user and
patient model (0001), the Wagtail administration (0002), session auth (0003), staff two-factor login
(0004), deployment (0005) and interface texts in the database (0006).
