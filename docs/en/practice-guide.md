# Practice guide

[Documentation](README.md) · [Deutsch](../de/practice-guide.md)

For the practice team. The administration is at `https://<your domain>/cms/` and is German by
default; each staff member can switch to English under "Konto → Einstellungen → Sprache".
Screenshots show the German administration with fictional data.

On every screen, **F1** or the round **?** button at the bottom right opens the help for that
screen. "Hilfe → Praxishandbuch" contains all help chapters on one page. The practice can adapt these
texts under "Texte der Website" (area `admin`).

## First sign-in

1. Sign in with e-mail and password.
2. The first time, scan the QR code with an authenticator app on your phone and enter the 6-digit
   code. Write down the ten backup codes and keep them safe.
3. Later sign-ins ask for the current code from the app.

Lost phone: Praxisleitung resets the second factor in "Benutzer" ("2FA zurücksetzen").

## Setting up the practice (Praxisleitung)

The home page shows "Einrichtung der Praxis" until every step is done:

![Admin home page with setup checklist](../images/admin/admin-home.png)

1. **Names**: name of the practice and of the doctor ("Einstellungen → Texte der Website", area "brand").
2. **Contact**: address, phone and e-mail ("Einstellungen → Kontakt").
3. **Website**: home page and "Über mich". Empty fields and texts in square brackets stay hidden on
   the website.
4. **Consultation times**: regular weekly times; add closures and special times when needed
   ("Praxis-Einstellungen"). For closures every visitor can read "Text für die Website"; private
   reasons belong in "Interne Notiz". Choose the federal state under "Feiertage von" in the
   appointment rules: public holidays then stay free automatically. Enter holidays of single
   municipalities as a closure.
5. **Appointment types**: at least one bookable type with its duration.
6. **Legal pages**: replace every placeholder "[… ergänzen]", have the texts reviewed and enter
   "Von der Praxis geprüft am". Without this the website shows drafts and is not opened to
   search engines.
7. **Reception account**: create an account in the role "Empfang" for each team member.
8. **Two-factor login**: every staff member sets it up at the first sign-in.

**Contact form (optional, off at first)**: the privacy policy first needs a reviewed section
"Kontaktformular"; new installations contain a template for it, in existing pages you add it yourself.
Then switch it on under "Einstellungen → Kontaktformular".

Also check the appointment rules ("Terminregeln": grid, break, how far ahead, reminders) and the
website content (home page, about me, first visit, FAQ, colours).

**E-mails and reminders** ("Einstellungen → Nachrichten und Erinnerungen", Praxisleitung):

- **Mailbox**: the website writes from the mailbox of the server or from your own (Google Workspace,
  Microsoft 365 or another provider). Enter the sender address and the password, then choose "Speichern und
  Test-E-Mail senden". Google needs an app password; Microsoft is phasing out signing in with a password.
  You need a data processing agreement with the provider; a personal mailbox is not enough.
- **What is sent**: e-mails about decisions, to the waiting list and reminders can be switched off one by
  one. Whoever gets no e-mail then appears in the call list. E-mails about the account itself (confirm the
  address, new password) always stay on.
- **Reminders by phone or SMS** are off at first.

**Search engines** show a short description of each page below the result. Change it under
"Einstellungen → Texte der Website" (area `seo`), best in no more than 160 characters.

## Daily work

- **Overview**: open requests and new registrations, today's appointments, "Tagesliste drucken".
- **Terminanfragen**: confirm or decline requests; the patient gets an e-mail either way. With
  "Verschiebung angefragt" the previous appointment stays booked: confirming cancels it, declining
  keeps it.
- **Kalender**: the week at a glance; click a free time to enter an appointment (for example after
  a phone call) or block time.
- **Enter or move an appointment**: choose a day and click a free time, also later today. Enter
  exceptions, such as a time outside consultation hours, directly in the field below.
- **Anrufliste** (call list): patients who have to hear something and get no e-mail, because it is switched
  off, could not be sent or there is no confirmed address. With reminders by phone or SMS switched on, it
  also shows on the last working day before whom to remind. Open it on the phone of the practice if you
  can: "Anrufen" dials, "SMS" opens a prepared message without name and type of appointment that you send
  yourself. Then choose "Erledigt".
- **Appointment reminders** only go to patients who have expressly agreed: when registering, in
  their settings or towards the practice. In the last case tick the box in the patient record; date and
  way are saved as proof. If somebody withdraws the consent, remove the tick. The privacy policy needs the
  section "Terminerinnerungen" for this (part of the template, add it yourself in existing pages).
- **Nicht erschienen** (no-show): record it at the appointment afterwards; a mistake can be undone in
  the same place. The patient gets no e-mail about it.
- **Wiederkehrende Blockierungen** (recurring blocks, "Praxis-Einstellungen", Praxisleitung): time
  without online booking every week or every two weeks, for example for a team meeting. The team can
  still enter appointments there. Appointments already booked stay; when you save you see which ones
  are affected. The same goes for public holidays. If the practice is open on a holiday, enter
  special consultation times.
- **Warteliste** (waiting list): patients join on the website themselves. When a time becomes free, the
  system writes to as many waiting patients as there is room for, the oldest entries first; after four
  hours the next ones follow. Confirm the request like any other. The patient record shows who is
  waiting.
- **Nachrichten** (messages, only with the contact form switched on): visitors write on the contact page.
  Open a message, answer by phone or e-mail and choose "Als erledigt markieren". The practice gets an
  e-mail without name and text to its address under "Kontakt". Anyone can enter any name: do not give
  out information about patients because of a message. Finished messages are deleted after 90 days
  (can be changed), open ones stay.
- **Patienten → neue Registrierungen**: check and approve new patients, or link the account to an
  existing patient record.
- **Block a patient** ("Patient sperren"): stops sign-in and online booking; future appointments are
  cancelled if you wish. "Sperre aufheben" undoes it (both Praxisleitung). "Registrierung erneut
  prüfen" reopens a registration that was rejected by mistake.
- **Neuigkeiten**: what patients did since your last visit; optional desktop notifications.
- **Berichte → Statistik** (statistics, Praxisleitung): appointments per month and appointment type –
  attended, no-show, cancelled, declined, not answered, booked online or entered by the practice; also
  as a CSV file for Excel. Totals only, no names. A moved appointment counts once. Deleted appointments
  are missing: with a deletion period in the appointment rules, save the file in time.

![Week calendar](../images/admin/admin-calendar.png)

![Help panel for the current screen](../images/admin/admin-help.png)

## Patient requests about their data (Praxisleitung)

- **Data export** (Art. 15 DSGVO): on the patient's page, "Datenauskunft" downloads everything
  stored. Hand it over securely.
- **Deletion** (Art. 17 DSGVO): "Patient löschen …" removes record, account and appointments after
  you type the last name; future appointments are cancelled with the usual e-mail. Check statutory
  retention obligations first. It cannot be undone.
- **Messages from the contact form** do not belong to a patient record: search for the name under
  "Nachrichten" and include them when you hand over or delete data.

## Rules for everyone

- Never write findings, diagnoses or other health details into notes or free-text fields.
- Use your own account; never share sign-in data.
- Log out on shared computers. The administration logs you out after 60 minutes without activity.
- Never upload documents with patient data to the website (the first-visit form must be blank).
