# Betrieb

[Dokumentation](README.md) · [English](../en/operations.md)

Für die technische Administration. Die genauen Befehle stehen in
[`deployment/README.md`](../../deployment/README.md); diese Seite erklärt, was wann zu tun ist.

## Vor dem ersten Patienten

- Datenschutz-Folgenabschätzung und Verzeichnis der Verarbeitungstätigkeiten (DSGVO).
- Verträge zur Auftragsverarbeitung (AVV) mit Hosting- und Mail-Anbieter.
- Rechtliche Seiten vervollständigt und in der Verwaltung als geprüft markiert; bis dahin
  meldet `deployment/go-live.sh` „NOT READY“ und Suchmaschinen bleiben ausgesperrt (`SITE_PUBLIC=0`).
- Eine verschlüsselte Kopie der Sicherungen außerhalb des Servers und eine getestete
  Wiederherstellung.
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

Wird später ein rechtlicher Text wieder unvollständig, läuft die Website weiter; die Praxisleitung
sieht auf der Startseite der Verwaltung eine rote Warnung.

## Was von selbst läuft

| Dienst | Aufgabe |
|--------|---------|
| `caddy` | HTTPS-Zertifikate, Dateien der Website, Sicherheits-Header |
| `django` | API und Verwaltung (gunicorn) |
| `scheduler` | Erinnerungen alle 15 Minuten; nächtliche Bereinigung: alte Registrierungen, alte Anmeldeversuche, abgelaufene Zähler der Anfragebegrenzung, vergangene Termine (nur wenn eine Frist gesetzt ist) |
| `backup` | Jede Nacht `database.dump`, `media.tar.gz`, `SHA256SUMS` in einem Ordner mit Datum; behält `BACKUP_KEEP_DAYS` Tage |
| `postgres` | Datenbank, nur im Docker-Netz erreichbar |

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
