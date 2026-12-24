# MedicalPractice – Dokumentation

Die Quelle dieser Dokumentation ist Englisch; diese deutsche Fassung ist eine Übersetzung mit
derselben Gliederung ([English](../en/README.md)).

MedicalPractice ist die Website **einer** Arztpraxis: öffentliche Praxisinformationen,
Online-Terminanfragen für freigegebene Patienten und eine Verwaltung für das Praxisteam. Alle
Personen und Daten in diesem Repository, in der Demo und auf den Bildschirmfotos sind erfunden.

| Dokument | Für wen | Inhalt |
|----------|---------|--------|
| [Überblick](overview.md) | alle | Was die Plattform kann, Rollen, wichtigste Abläufe |
| [Handbuch für die Praxis](practice-guide.md) | Praxisteam | Tägliche Arbeit in der Verwaltung |
| [Anleitung für Patienten](patient-guide.md) | Patienten, Support | Registrierung, Buchung, Konto |
| [Architektur](architecture.md) | Entwickler | Bausteine, wo der Code liegt, API, Tests, CI |
| [Betrieb](operations.md) | technische Administration | Installation, Updates, Sicherungen, Rückkehr |
| [Übersetzungen](translations.md) | Praxis, Entwickler | Wie Texte und Sprachen funktionieren |

Weitere Verweise:

- Entscheidungen: [Architekturentscheidungen (ADR)](../adr/README.md)
- API-Vertrag: [`docs/api/openapi.yaml`](../api/openapi.yaml)
- Server-Stack im Detail: [`deployment/README.md`](../../deployment/README.md)
- Änderungen: [`CHANGELOG.md`](../../CHANGELOG.md)

> MedicalPractice ist keine zertifizierte Medizinsoftware. Bevor Patienten es nutzen, braucht die
> Praxis eine Datenschutzprüfung (DSGVO), Verträge zur Auftragsverarbeitung mit ihren Dienstleistern
> und geprüfte Rechtstexte.
