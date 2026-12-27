# ADR 0008: Mailbox of the practice in the admin, password encrypted

Status: accepted (2026-12-27)

## Context

The practice wants to choose itself from which mailbox the website sends e-mails (Google Workspace,
Microsoft 365 or any other provider) without access to the server and without being tied to one service.
The server then has to store a mailbox password, and database backups contain everything that is stored.

## Options

1. **Any provider over SMTP**, settings in the database, password encrypted with `cryptography`.
2. "Sign in with Google/Microsoft" (OAuth) - no password, but one app registration and review per
   provider, and other providers would still need SMTP.
3. Only `EMAIL_*` in the server settings, as before - every change needs the technical administrator.

## Decision

Option 1. Option 3 stays the default until the practice enters a mailbox.

- `notifications.mail.PracticeEmailBackend` is the only place that decides about the mailbox, so account,
  appointment and system e-mails all follow the setting.
- Connections always use TLS (port 587 or 465) and need a public host name, so the form cannot be used to
  reach services inside the server.
- The password is encrypted (Fernet: AES-128-CBC and HMAC-SHA256) with a key derived from
  `DJANGO_SECRET_KEY`. It is never shown again, neither in the form nor in logs or error messages.
- `cryptography` is maintained by the Python Cryptographic Authority; Django has signing but no encryption.

## Consequences

- A database copy alone does not reveal the password; whoever takes over the server can read it. Use an
  app password for this one purpose, never the main password of the mailbox.
- After a change of `DJANGO_SECRET_KEY` the password must be entered again unless the old key is listed in
  `SECRET_KEY_FALLBACKS`. Until then e-mails fail visibly; they do not silently use another sender.
- Google needs an app password. Microsoft is phasing out password logins for SMTP; if a practice needs
  Microsoft 365 in the long run, OAuth has to be added for it.
