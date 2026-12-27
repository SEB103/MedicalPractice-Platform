# Architektur

[Dokumentation](README.md) · [English](../en/architecture.md)

## Bausteine

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| C[Caddy]
    C -->|/ statische Dateien| W[Quasar-Website]
    C -->|/api/ /cms/ /documents/| D[Django + DRF + Wagtail<br>gunicorn]
    D --> P[(PostgreSQL)]
    D -->|SMTP| M[Mail-Anbieter]
    S[Scheduler] --> P
    S -->|Erinnerungen| M
    K[Backup] --> P
```

- **Website** (`frontend/`): Vue 3, Quasar, TypeScript. Eine Single-Page-Anwendung mit
  einer Adresse je Seite (`/termine`); Caddy liefert dafür immer `index.html`, ältere Links mit `/#/`
  leitet die Website weiter. Seiten mit einer Beschreibung (`descriptionKey` in `routes.ts`) dürfen in
  Suchmaschinen, alle anderen tragen `noindex`. Sie spricht mit Django nur über die versionierte REST-API `/api/v1/`.
- **Backend** (`backend/`): Django verantwortet alle Regeln, Berechtigungen, Termine und Daten.
  Django REST Framework liefert die API; Wagtail ist die Praxisverwaltung unter `/cms/`.
- **Datenbank**: PostgreSQL 16. Zeiten werden in UTC gespeichert und in Europe/Berlin angezeigt.
- **Server**: Docker Compose mit Caddy (HTTPS), Django, Scheduler, PostgreSQL und Backup
  ([Betrieb](operations.md), ADR 0005).

## Wo der Code liegt

| Pfad | Aufgabe |
|------|---------|
| `backend/config/` | Einstellungen, URLs, Fehlerformat der API, Sprache einer Anfrage (`language.py`) |
| `backend/accounts/` | Login-Konto (eigenes `User`-Modell), Sitzungen, Login-Begrenzung, Zwei-Faktor-Anmeldung für das Team, Rollen (`roles.py`), Anmeldebericht |
| `backend/patients/` | Patientenakte, Freigabe, Einladung, Datenauskunft und Löschung, Bereinigung alter Registrierungen |
| `backend/appointments/` | Termine, Verfügbarkeit und freie Zeiten, Buchungsregeln (`services.py`), Kalender in der Verwaltung, Tagesliste, Aufbewahrung |
| `backend/practice/` | Terminarten, Sprechzeiten, Schließzeiten, Terminregeln, Einrichtungs-Checkliste |
| `backend/cms/` | Inhalte der Website und rechtliche Seiten (deutsche/englische Felder), Content-API, Branding der Verwaltung |
| `backend/notifications/` | E-Mails an Patienten, Kalenderdateien (`.ics`), Erinnerungen, Scheduler, Live-Benachrichtigungen für das Team |
| `backend/operations/` | Ergebnisse der regelmäßigen Aufgaben, Systemstatus, Warn-E-Mails, Bereitschafts-Adresse |
| `backend/texts/` | Oberflächentexte aus der Datenbank, Text-API, Texteditor, Hilfe und Handbuch der Verwaltung |
| `backend/contact/` | Kontaktformular der Website: Nachrichten, Einstellung und „Nachrichten“ in der Verwaltung |
| `backend/waitlist/` | Warteliste: Einträge der Patienten und E-Mails über freie Zeiten |
| `backend/locale/` | Deutsche Übersetzung der Beschriftungen der Verwaltung (`django.po`, kompiliert `django.mo`) |
| `i18n/catalog/` | Oberflächentexte: `en.json` (Quelle), `de.json` (Übersetzung) |
| `frontend/src/` | Seiten, Layouts, Komponenten, typisierte API-Dienste (`services/`), Stores, Hilfethemen |
| `frontend/src/mocks/` | Erfundene Daten für die statische Demo ohne Backend |
| `docs/api/openapi.yaml` | Generierter API-Vertrag; die Typen der Website werden daraus erzeugt |
| `e2e/` | Browser-Tests mit Playwright |
| `deployment/` | Compose-Dateien, Caddy, Backup-Skripte, Smoke-Test |

## API

- Jede Verbindung läuft über `/api/v1/`; die API-Version ist unabhängig von der Produktversion.
- Anmeldung: Django-Sitzungscookie mit CSRF-Schutz; Fehler haben ein einheitliches JSON-Format
  (ADR 0003).
- Jeder Endpunkt prüft Berechtigungen auf dem Server, auch die Zugehörigkeit einzelner Objekte.
  Patienten sehen nur ihre eigenen Daten; die Website vertraut keinen vom Browser gesendeten Rollen.
- Der Vertrag wird mit drf-spectacular erzeugt:
  `python manage.py spectacular --validate --fail-on-warn --file ../docs/api/openapi.yaml`,
  danach aktualisiert `npm run api:types` in `frontend/` die Datei `src/types/api-schema.d.ts`.
- Das aktuelle Schema gibt es auch unter `/api/v1/schema/`.

## Statische Demo

`MEDICALPRACTICE_API` wählt beim Build die Datenquelle: `http` nutzt die Django-API, der Standard
`mock` erfundene Daten im Browser. Die Demo auf GitHub Pages ist ein Mock-Build
([`GITHUB_PAGES.md`](../GITHUB_PAGES.md)); sie hat keinen Server, kein Login und keine echten Termine.

## Tests und CI

| Ebene | Werkzeug | Wo |
|-------|----------|----|
| Fachlogik, API, Berechtigungen, Verwaltung | pytest + pytest-django gegen PostgreSQL | `backend/tests/` |
| Einheiten und Komponenten der Website | Vitest | `frontend/tests/` |
| Typen und Stil | vue-tsc, ESLint; Ruff für Python | `frontend/`, `backend/ruff.toml` |
| Abläufe, Barrierefreiheit | Playwright + axe | `e2e/tests/` |
| Server-Stack | Docker-Build, Smoke-Test, Backup/Wiederherstellung | `deployment/` |

GitHub-Actions-Workflows (`.github/workflows/`): Django backend CI, Quasar CI and GitHub Pages,
E2E browser tests, Deployment images, Release images (veröffentlicht nur aus einem Tag `vX.Y.Z`, der
zu `packaging/product.json` passt) und Product scaffold CI (Struktur und Links der Dokumentation).

## Entscheidungen

Architekturentscheidungen stehen in [`docs/adr/`](../adr/README.md), zum Beispiel Benutzer- und
Patientenmodell (0001), Wagtail-Verwaltung (0002), Sitzungsanmeldung (0003), Zwei-Faktor-Anmeldung
für das Team (0004), Bereitstellung (0005) und Oberflächentexte in der Datenbank (0006).
