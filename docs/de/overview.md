# Überblick

[Dokumentation](README.md) · [English](../en/overview.md)

## Was es ist

MedicalPractice ist eine Webplattform für eine einzelne private Arztpraxis. Eine Installation dient
einer Praxis; einen Betrieb für mehrere Praxen gibt es nicht.

- **Website** (standardmäßig Deutsch, auf Wunsch Englisch): Praxis, Leistungen, Sprechzeiten,
  Kontakt, Hinweise zum Erstbesuch, FAQ, rechtliche Seiten.
- **Patientenbereich**: Registrierung, Terminanfragen, eigene Termine, Profil und Einstellungen.
- **Praxisverwaltung** (`/cms/`): Terminanfragen, Kalender, Patienten, Einstellungen, Inhalte der
  Website, Texte und Team.

![Startseite der Demo-Praxis](../images/de/home.png)

## Rollen

| Rolle | Wer | Darf |
|-------|-----|------|
| Besucher | alle | Website lesen, freie Zeiten sehen |
| Patient (wartend) | registriert, noch nicht freigegeben | anmelden, freie Zeiten sehen, auf Freigabe warten |
| Patient (freigegeben) | von der Praxis freigegeben | Termine anfragen, absagen und verschieben, Kontaktdaten ändern |
| Empfang | Praxisteam | Termine, Anfragen, Kalender, Patienten |
| Praxisleitung | Ärztin/Arzt, Praxismanagement | zusätzlich Einstellungen, Website, Texte, Team, Datenauskunft und Löschung |
| Technische Administration | IT-Dienstleister | Server, Updates, Sicherungen; `createsuperuser` |

Ein Login-Konto ist noch kein Patient: Die Praxis entscheidet, wer freigegeben wird. Das Praxisteam
meldet sich mit Passwort und einem Code aus einer Authenticator-App an (Zwei-Faktor-Anmeldung).

## Wichtigste Abläufe

### Von der Registrierung zum Termin

```mermaid
sequenceDiagram
    actor P as Patient
    participant W as Website
    participant A as Praxisverwaltung
    P->>W: Registrieren (Name, Geburtsdatum, E-Mail, Passwort)
    W-->>P: E-Mail: Adresse bestätigen
    P->>W: Adresse bestätigen
    A->>A: Registrierung prüfen, freigeben
    A-->>P: E-Mail: freigegeben
    P->>W: Termin anfragen (Terminart, Tag, Uhrzeit)
    A->>A: Anfrage bestätigen oder ablehnen
    A-->>P: E-Mail mit Kalenderdatei (.ics)
    W-->>P: Erinnerung per E-Mail vor dem Termin (optional)
```

Die Praxis kann einen Patienten auch selbst anlegen (zum Beispiel nach einem Anruf) und einen
Einladungslink schicken, mit dem der Patient ein Passwort wählt.

### Zustände eines Termins

```mermaid
stateDiagram-v2
    state "Bestätigt" as Bestaetigt
    state "Nicht erschienen" as NichtErschienen
    [*] --> Angefragt: Patient fragt an
    [*] --> Bestaetigt: Praxis trägt ein
    Angefragt --> Bestaetigt: Praxis bestätigt
    Angefragt --> Abgelehnt: Praxis lehnt ab
    Angefragt --> Abgesagt: Patient sagt ab
    Bestaetigt --> Abgesagt: Patient oder Praxis sagt ab
    Bestaetigt --> NichtErschienen: Patient kam nicht
    Bestaetigt --> [*]: Termin hat stattgefunden
```

Patienten können online bis zum Vortag ändern oder absagen. Möchten sie einen
bestätigten Termin verschieben, bleibt er bestehen, bis die Praxis die neue Zeit bestätigt; lehnt sie
ab, behalten sie ihn. Eine noch offene Anfrage wird beim Verschieben sofort ersetzt.

## Datenschutz von Anfang an

- Gespeichert wird nur, was für Termine nötig ist: Name, Geburtsdatum, Kontaktdaten, Termine. Keine
  Befunde, Diagnosen oder Gesundheitsfragebögen.
- E-Mails und Desktop-Benachrichtigungen enthalten keine medizinischen Angaben.
- Terminerinnerungen gibt es nur mit ausdrücklicher Einwilligung; sie lässt sich jederzeit widerrufen.
- Patienten erhalten über die Praxis eine Datenauskunft und die Löschung (Art. 15, 17 DSGVO).
- Vergangene Termine können nach einer Frist automatisch gelöscht werden, die die Praxis nach
  rechtlicher Prüfung festlegt.

## Hilfe

Website und Verwaltung haben eine eingebaute Hilfe: **F1** oder der **?**-Knopf. Die Verwaltung hat
außerdem ein vollständiges Handbuch unter „Hilfe → Praxishandbuch“; das
[Handbuch für die Praxis](practice-guide.md) beschreibt die wichtigsten Aufgaben Schritt für Schritt.
