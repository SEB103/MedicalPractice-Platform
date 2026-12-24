# MedicalPractice Platform

The website of **one** medical practice: practice information, online appointment requests for
approved patients and an administration for the practice team.
Django, Django REST Framework, Wagtail and PostgreSQL on the server; Vue 3, Quasar and TypeScript in
the browser, connected through the versioned REST API `/api/v1/`.

**Documentation:** [English](docs/en/README.md) · [Deutsch](docs/de/README.md)

| | |
|---|---|
| What it does, roles, workflows | [Overview](docs/en/overview.md) · [Überblick](docs/de/overview.md) |
| For the practice team | [Practice guide](docs/en/practice-guide.md) · [Handbuch für die Praxis](docs/de/practice-guide.md) |
| For patients | [Patient guide](docs/en/patient-guide.md) · [Anleitung für Patienten](docs/de/patient-guide.md) |
| For developers | [Architecture](docs/en/architecture.md) · [Architektur](docs/de/architecture.md) |
| Server operation | [Operations](docs/en/operations.md) · [Betrieb](docs/de/operations.md), [`deployment/README.md`](deployment/README.md) |
| Languages and texts | [Translations](docs/en/translations.md) · [Übersetzungen](docs/de/translations.md) |

**Status:** working application with tests and CI, plus a static demo on
[GitHub Pages](docs/GITHUB_PAGES.md). It is not certified medical software. Before patients use it,
the practice needs a data protection review (DSGVO), data processing agreements and reviewed legal
texts. All people and data in this repository are fictional; never put real patient data into
source, tests, demos or screenshots.

This repository builds, tests and deploys on its own; AI tooling lives in a separate repository and
is never part of it ([`docs/REPOSITORY_POLICY.md`](docs/REPOSITORY_POLICY.md)). The product version is
kept in `packaging/product.json`; the API version `/api/v1/` is independent. Changes are listed in
[`CHANGELOG.md`](CHANGELOG.md).

## License

MIT. Reassess the licenses of dependencies before distributing the full application.

## Run locally from VS Code (one click)

Requirements: a running Docker engine with `docker compose` (Docker Desktop, or Rancher Desktop with the
container engine "dockerd (moby)"), Python 3.12+, Node.js 24+, VS Code with the recommended extensions
(Python/debugpy). Open the repository folder in VS Code and use **Run and Debug** (Ctrl+Shift+D); choose an
entry in the dropdown at the top and press ▶:

1. **⚙ Einrichten (einmalig)** — creates `backend/.venv`, installs Python and npm packages.
2. **⚙ Demo-Daten anlegen** — starts PostgreSQL and Mailpit, applies migrations, adds fictional services/hours and demo
   accounts (passwords in the ignored file `backend/.env.demo-login`).
3. **▶ Praxis starten (alles)** — every time: PostgreSQL, Mailpit + migrations, Django with debugger
   (http://127.0.0.1:8000/cms/) and the Quasar site in real API mode (http://localhost:9000, opens
   automatically). E-mails to patients appear at http://127.0.0.1:8025 and never leave your computer.
   Stop everything with ■.

**✉ Terminerinnerungen senden** sends the reminders that are due now (a server runs this on a schedule).

**Practice admin notifications:** open `/cms/` → "Neuigkeiten" → "Desktop-Benachrichtigungen aktivieren" to get Windows pop-ups for new requests, cancellations and registrations while the admin is open. In Chrome or Edge, "Als App installieren" on the same page (or the install icon in the address bar) installs the admin as its own window with the number of open tasks on its taskbar icon.

**Staff two-factor login:** the first admin login asks to scan a QR code with an authenticator app and shows ten backup codes; later logins ask for the 6-digit code. For local development only you may start Django with `STAFF_2FA_REQUIRED=0` (together with `DJANGO_DEBUG=1`) to skip it.

**Documentation:** `npm run docs:links` checks the relative links and images of all Markdown files (CI
does the same). `npm run docs:screenshots` renews the pictures in `docs/images/` from the fictional e2e data
(needs the same PostgreSQL and Mailpit as the browser tests).

**Browser tests (Playwright):** with PostgreSQL and Mailpit running (step 3 or
`docker compose -f deployment/compose.dev.yml up -d`) run `npx playwright install chromium` once in `e2e/`, then
`npm run e2e` (`npm run e2e -- --project=desktop` for desktop only, `--headed` to watch). Playwright recreates the
separate database `medicalpractice_e2e` with fictional data and starts Django on :8100 and the site on :9100, so
the development database and servers are not touched. CI runs the same suite on every pull request.

**⚠ Datenbank zurücksetzen** deletes and recreates the **local** test database after typing `JA`.
The same steps work in a terminal: `node scripts/dev.mjs setup|seed|reset`. Development only — no real
patient data.
