# Changelog

## [Unreleased]
- Patient self-service: change the password in "Einstellungen" (other devices are signed out, a notice e-mail is sent), confirm the e-mail address with a link sent after registration (valid 3 days, can be re-sent), and delete the website account. Decision e-mails and reminders now go only to confirmed account addresses; existing accounts count as confirmed, and staff see in the patient record and after decisions when a patient has not confirmed yet. Deleting the account cancels open requests and future appointments; a registration the practice never approved is deleted completely, an approved patient's record and history stay with the practice. New endpoints: `POST /api/v1/me/password/`, `POST /api/v1/me/delete/`, `POST /api/v1/auth/verify-email/`, `POST /api/v1/me/verify-email/resend/`; `GET /api/v1/me/` returns `email_verified`.
- Live notifications in the practice admin: counters at "Terminanfragen", "Patienten" and in the browser tab title, a "Neuigkeiten" list of new requests, patient cancellations and website registrations, optional desktop pop-ups without patient names, and an installable admin app (Chrome/Edge) with a count on its taskbar icon. The open admin checks for news once a minute; nothing is sent by e-mail or through push services.
- Appointment reminders: one e-mail before each confirmed appointment (default: the day before, setting "Terminerinnerung" in "Terminregeln", 0 = off), sent by `manage.py send_appointment_reminders`, which a scheduler must run every 15–60 minutes. Patients can turn reminders off in their settings (`reminders_enabled` in `/api/v1/me/`), the practice in the patient record.
- Fixed: appointment and patient records in the practice admin showed times in UTC instead of local time.
- Patient e-mails: patients are told when the practice approves or rejects a registration and when it confirms, declines, cancels, moves or books an appointment. Messages contain only the decision, date and time. Local development uses Mailpit.
- Application MVP: accounts and patient approval, server-side availability and booking, Wagtail practice admin, editable website content, and the Quasar website in real API mode next to the static demo.
- Scaffold v0.1.1: cross-platform `.gitattributes`, explicit AI `generated/` exclusion, tracked-file boundary audit, and instructions for copying into an existing Git checkout.
- Do not check in static archive SHA-256 manifests that would immediately become stale.
- Initial clean public repository scaffold: independent backend/frontend directories, minimal GitHub Actions scaffold validator, packaging metadata, documentation, and explicit AI-free .gitignore.

No published release yet. Not approved for real patient data.
