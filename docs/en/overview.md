# Overview

[Documentation](README.md) · [Deutsch](../de/overview.md)

## What it is

MedicalPractice is a web platform for a single private medical practice. One installation serves
one practice; there is no multi-practice operation.

- **Website** (German by default, English on request): practice, services, consultation times,
  contact, first-visit information, FAQ, legal pages.
- **Patient area**: registration, appointment requests, own appointments, profile and settings.
- **Practice administration** (`/cms/`): appointment requests, calendar, patients, settings,
  website content, texts and team.

![Home page of the demo practice](../images/en/home.png)

## Roles

| Role | Who | May |
|------|-----|-----|
| Visitor | anyone | read the website, see free times |
| Patient (pending) | registered, not yet approved | sign in, see free times, wait for approval |
| Patient (approved) | approved by the practice | request, cancel and move appointments, edit contact details |
| Empfang (reception) | practice staff | appointments, requests, calendar, patients |
| Praxisleitung (practice management) | doctor, practice manager | additionally settings, website, texts, team, data export and deletion |
| Technical administrator | IT service | server, updates, backups; `createsuperuser` |

A login account is not a patient: the practice decides who is approved. Staff sign in with password
and a code from an authenticator app (two-factor login).

## Main workflows

### From registration to appointment

```mermaid
sequenceDiagram
    actor P as Patient
    participant W as Website
    participant A as Practice admin
    P->>W: Register (name, date of birth, e-mail, password)
    W-->>P: E-mail: confirm address
    P->>W: Confirm address
    A->>A: Check registration, approve
    A-->>P: E-mail: approved
    P->>W: Request appointment (type, day, time)
    A->>A: Confirm or decline request
    A-->>P: E-mail with calendar file (.ics)
    W-->>P: Reminder e-mail before the appointment (optional)
```

A practice can also enter a patient itself (for example after a phone call) and send an invitation
link with which the patient chooses a password.

### Appointment states

```mermaid
stateDiagram-v2
    state "No-show" as NoShow
    [*] --> Requested: patient requests
    [*] --> Confirmed: practice books
    Requested --> Confirmed: practice confirms
    Requested --> Declined: practice declines
    Requested --> Cancelled: patient cancels
    Confirmed --> Cancelled: patient or practice cancels
    Confirmed --> NoShow: patient did not come
    Confirmed --> [*]: appointment took place
```

Patients can change or cancel online until the day before the appointment. If they ask to
move a confirmed appointment, it stays valid until the practice confirms the new time; if the practice
declines, they keep it. Moving a request that is still open replaces it at once.

## Privacy by design

- Only data needed for appointments is stored: name, date of birth, contact details, appointments.
  No findings, diagnoses or health questionnaires.
- E-mails and desktop notifications contain no medical details.
- Appointment reminders need the patient's express consent, which can be withdrawn at any time.
- Patients can get a data export and deletion through the practice (Art. 15, 17 DSGVO).
- Past appointments can be deleted automatically after a period the practice sets after legal review.

## Help

The website and the administration have built-in help: press **F1** or the **?** button. The
administration also has a complete handbook under "Hilfe → Praxishandbuch"; the
[practice guide](practice-guide.md) describes the main tasks step by step.
