# Betrieb

[Dokumentation](README.md) · [English](../en/operations.md)

Für die technische Administration. Die genauen Befehle stehen in
[`deployment/README.md`](../../deployment/README.md); diese Seite erklärt, was wann zu tun ist.

## Vor dem ersten Patienten

- Datenschutz-Folgenabschätzung und Verzeichnis der Verarbeitungstätigkeiten (DSGVO).
- Verträge zur Auftragsverarbeitung (AVV) mit Hosting- und Mail-Anbieter.
- Rechtliche Seiten vervollständigt und in der Verwaltung als geprüft markiert; bis dahin
  meldet `deployment/go-live.sh` „NOT READY“ und Suchmaschinen bleiben ausgesperrt (`SITE_PUBLIC=0`).
- Die verschlüsselte Kopie der Sicherungen außerhalb des Servers ist eingeschaltet, ihr Passwort liegt
  auch außerhalb des Servers, und eine Wiederherstellung daraus wurde getestet
  ([Anleitung](../../deployment/README.md#copy-outside-the-server)).
- `ALERT_EMAIL` ist eine Adresse, die jemand liest, und ein externer Monitor ruft
  `https://<Domain>/api/v1/health/ready/` ab (siehe [Wenn etwas ausfällt](#wenn-etwas-ausfällt)).
- Die Aufbewahrungsfrist für vergangene Termine nach rechtlicher Prüfung festgelegt (leer = behalten).

## Installation

Ein Server mit Docker Compose, eine Domain und die Ports 80 und 443. Kurz gefasst:

1. `deployment/.env.prod.example` nach `deployment/.env.prod` kopieren und jeden Wert ausfüllen
   (Geheimnisse, Domain, Mailserver). Diese Datei nie einchecken.
2. Images bauen oder laden, `migrate` als eigenen Schritt ausführen, den Stack starten, `smoke.sh`
   ausführen.
3. Die technische Administration mit `createsuperuser` anlegen; die Konten der Praxis in der
   Verwaltung anlegen. Alle Mitarbeitenden richten bei der ersten Anmeldung die
   Zwei-Faktor-Anmeldung ein.
4. Nach einigen Tagen mit funktionierendem HTTPS `DJANGO_HSTS_SECONDS` erhöhen.

Der Server startet auch mit unfertigen Texten, denn die Praxis füllt sie in der Verwaltung aus.
Danach arbeitet die Praxis „Einrichtung der Praxis“ auf der Startseite der Verwaltung ab (siehe
[Handbuch für die Praxis](practice-guide.md)).

## Freigabe für Patienten

1. Alle Punkte der „Einrichtung der Praxis“ sind erledigt, `PRACTICE_NAME` enthält den echten Namen.
2. `sh deployment/go-live.sh` prüft das und endet mit „READY“.
3. `SITE_PUBLIC=1` setzen und neu starten: erst jetzt dürfen Suchmaschinen die Website aufnehmen.
   `robots.txt` nennt ihnen dann `https://<Domain>/sitemap.xml` mit allen öffentlichen Seiten; bis dahin
   sperrt `robots.txt` sie aus. Bis eine neue Website in den Ergebnissen erscheint, vergehen oft Tage bis
   Wochen.

Wird später ein rechtlicher Text wieder unvollständig, läuft die Website weiter; die Praxisleitung
sieht auf der Startseite der Verwaltung eine rote Warnung.

## Was von selbst läuft

| Dienst | Aufgabe |
|--------|---------|
| `caddy` | HTTPS-Zertifikate, Dateien der Website, Sicherheits-Header |
| `django` | API und Verwaltung (gunicorn) |
| `scheduler` | Erinnerungen und E-Mails an die Warteliste alle 15 Minuten; nächtliche Bereinigung: alte Wartelisten-Einträge, erledigte Nachrichten des Kontaktformulars, alte Registrierungen, alte Anmeldeversuche, abgelaufene Zähler der Anfragebegrenzung, vergangene Termine (nur wenn eine Frist gesetzt ist); stündlich eine Systemprüfung |
| `backup` | Jede Nacht `database.dump`, `media.tar.gz`, `SHA256SUMS` in einem Ordner mit Datum; behält `BACKUP_KEEP_DAYS` Tage |
| `offsite` | Wenn eingeschaltet: verschlüsselte Kopie jeder Sicherung in einen Speicher außerhalb des Servers; behält 14 tägliche, 8 wöchentliche und 6 monatliche Kopien |
| `postgres` | Datenbank, nur im Docker-Netz erreichbar |

## Wenn etwas ausfällt

Der Zeitplaner prüft den Server jede Stunde. Er schickt eine E-Mail an `ALERT_EMAIL`, wenn ein Problem
auftritt, und eine, wenn es behoben ist; die Praxisleitung sieht „Systemstatus“ auf der Startseite der
Verwaltung, solange das Problem besteht. `manage.py check_system` startet die Prüfung sofort.

| Meldung | Was zu tun ist |
|---------|----------------|
| Die Datensicherung ist fehlgeschlagen oder zu alt (über 26 Stunden) | `docker compose ... logs backup`; oft ist die Festplatte voll oder `BACKUP_DIR` nicht beschreibbar. Danach `backup.sh once` ausführen. |
| Die Kopie außerhalb des Servers ist fehlgeschlagen oder zu alt | `docker compose ... logs offsite`; oft sind die Zugangsdaten falsch oder der Speicher ist voll. Danach `offsite.sh once` ausführen. |
| Eine Aufgabe läuft nicht wie geplant (kein Erfolg seit zwei Intervallen) | `docker compose ... logs scheduler` zeigt den Fehler. |
| E-Mails können nicht verschickt werden | `EMAIL_*` in `.env.prod` und den Mail-Anbieter prüfen. Erinnerungen werden automatisch erneut verschickt, andere E-Mails nicht: Das Team sollte diese Patienten anrufen. |
| Der Zeitplaner läuft nicht | `docker compose ... ps` und `logs scheduler`, danach `up -d`. |

Wenn der Mailserver, der Zeitplaner oder der ganze Server ausfällt, kommt keine E-Mail an. Deshalb muss
ein externer Monitor `/api/v1/health/ready/` abrufen: Die Adresse antwortet mit 200, solange die
Datenbank arbeitet und der Zeitplaner sich in den letzten 5 Minuten gemeldet hat, sonst mit 503. Sie
zeigt keine Einzelheiten.

Logs gehen an den Log-Treiber von Docker und werden rotiert; sie enthalten keine Request-Header und
keine Einladungs-Tokens.

## Updates

1. Den [CHANGELOG](../../CHANGELOG.md) der neuen Version lesen.
2. Die neuen Image-Digests in `.env.prod` eintragen und die alten als Kommentar behalten.
3. Eine frische Sicherung anlegen.
4. Laden, `migrate`, starten, `smoke.sh`.
5. Nach dem Update werden Oberflächentexte aus dem neuen Katalog automatisch geladen; von der Praxis
   geänderte Texte bleiben erhalten.

## Rückkehr zur vorigen Version

Die vorigen Image-Digests wieder eintragen und neu starten. Hat die neue Version die Datenbank so
geändert, dass die alte Version sie nicht nutzen kann, die vor dem Update angelegte Sicherung in eine
neue Datenbank wiederherstellen, statt an Ort und Stelle zurückzugehen.

## Wiederherstellung

`restore.sh` stellt nur in eine **neue** Datenbank wieder her und lehnt eine vorhandene ab. Die
wiederhergestellten Daten prüfen, dann `POSTGRES_DB` darauf setzen und neu starten. Eine
Wiederherstellung nach der ersten Betriebswoche und nach jedem größeren Update testen.

## Konten und Zugang

- Zweiter Faktor verloren: Die Praxisleitung nutzt „2FA zurücksetzen“ unter „Benutzer“; die
  technische Administration kann `manage.py reset_2fa <email>` ausführen.
- Wiederholte Fehlanmeldungen werden je Konto und Adresse für eine Weile gesperrt; die Praxisleitung
  sieht sie unter „Berichte → Anmeldungen“.
- Djangos eigene Admin-Oberfläche (`/django-admin/`) ist auf Servern aus, außer mit
  `DJANGO_ADMIN_ENABLED=1`.

## Lokale Entwicklung

Siehe [README](../../README.md#run-locally-from-vs-code-one-click): Startkonfigurationen für
VS Code, PostgreSQL und Mailpit über `deployment/compose.dev.yml`, nur erfundene Demo-Daten.
