# MedicalPractice documentation

English is the source of this documentation; the [German version](../de/README.md) is a translation
with the same structure.

MedicalPractice is the website of **one** medical practice: public practice information, online
appointment requests for approved patients and an administration for the practice team. All people
and data in this repository, its demo and its screenshots are fictional.

| Document | For whom | Content |
|----------|----------|---------|
| [Overview](overview.md) | everyone | What the platform does, roles, main workflows |
| [Practice guide](practice-guide.md) | practice team | Daily work in the administration |
| [Patient guide](patient-guide.md) | patients, support | Registration, booking, account |
| [Architecture](architecture.md) | developers | Components, where the code lives, API, tests, CI |
| [Operations](operations.md) | technical administrator | Installation, updates, backups, rollback |
| [Translations](translations.md) | practice, developers | How texts and languages work |

Further references:

- Decisions: [architecture decision records](../adr/README.md)
- API contract: [`docs/api/openapi.yaml`](../api/openapi.yaml)
- Server stack in detail: [`deployment/README.md`](../../deployment/README.md)
- Changes: [`CHANGELOG.md`](../../CHANGELOG.md)

> MedicalPractice is not certified medical software. Before patients use it, the practice needs a
> data protection review (DSGVO), data processing agreements with its providers and reviewed legal
> texts.
