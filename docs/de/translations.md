# Übersetzungen

[Dokumentation](README.md) · [English](../en/translations.md)

MedicalPractice hat zwei Sprachen: Englisch ist die Quelle, Deutsch die Übersetzung und die
Standardsprache für Besucher (ADR 0006). Es gibt drei Arten von Text.

## 1. Oberflächentexte (Website, E-Mails, Hilfe)

- Der Code enthält nur Schlüssel wie `booking.submit`, nie sichtbaren Text. ESLint lehnt Text ab, der
  direkt in Vue-Templates steht.
- Die Texte liegen in `i18n/catalog/en.json` (Quelle) und `de.json` (Übersetzung): flache Objekte
  `{"schlüssel": "Text"}` mit denselben Schlüsseln und denselben Platzhaltern (`{date}`) in beiden
  Dateien.
- `migrate` und `manage.py sync_texts` übernehmen neue und geänderte Texte aus dem Katalog in die
  Datenbank. Texte, die die Praxis in der Verwaltung geändert hat, werden nie überschrieben.
- Die Website lädt die Texte über `GET /api/v1/texts/?lang=de|en` und nutzt die im Bundle
  enthaltenen Texte, wenn der Server nicht erreichbar ist. E-Mails und Kalenderdateien verwenden die
  gespeicherte Sprache des Patienten.
- Die Praxisleitung bearbeitet Texte unter „Texte der Website“: Suche, Filter nach Bereich und
  Sprache, „Nur Texte ohne deutsche Übersetzung“. Platzhalter müssen wie in der englischen Quelle
  bleiben.

Einen Text als Entwickler hinzufügen oder ändern: den Schlüssel in beiden Katalogdateien ergänzen,
ihn mit `t('schlüssel')` in der Website oder `{% text "schlüssel" %}` in Templates verwenden, die
Tests ausführen (sie prüfen, dass beide Kataloge dieselben Schlüssel und Platzhalter haben und jeder
im Code verwendete Schlüssel existiert).

## 2. Inhalte der Praxis (in der Verwaltung geschrieben)

Startseite, Über mich, Kontakthinweise, Erstbesuch, FAQ, Terminarten und rechtliche Seiten haben
einen Reiter „Deutsch“ und einen Reiter „Englisch“. Englische Besucher sehen den englischen Text, wo
er ausgefüllt ist, sonst den deutschen. Rechtliche Seiten wechseln nur auf Englisch, wenn Titel und
Abschnitte übersetzt sind; maßgeblich bleibt die deutsche Fassung.

## 3. Beschriftungen der Verwaltung

Beschriftungen, Meldungen und Seitentexte der Verwaltung stehen im Code auf Englisch (`gettext`) und
sind in `backend/locale/de/LC_MESSAGES/django.po` übersetzt. Nach einer Änderung an der `.po`-Datei
`python manage.py compile_translations` ausführen (ohne GNU gettext) und `django.mo` mit einchecken.
Ein Test schlägt fehl, wenn eine Beschriftung keine deutsche Übersetzung hat.

## Eine dritte Sprache hinzufügen

Möglich, aber mehr als eine Katalogdatei:

1. Die Sprache in `LANGUAGES` in `backend/config/settings.py` sowie in der Sprachliste und im
   Umschalter der Website (`frontend/src/i18n/`) ergänzen.
2. `i18n/catalog/<code>.json` mit allen Schlüsseln aus `en.json` anlegen.
3. Für die Verwaltung: `backend/locale/<code>/LC_MESSAGES/django.po`.
4. Inhalte der Praxis haben feste deutsche und englische Felder; eine weitere Sprache braucht neue
   Modellfelder, eine Migration und einen zusätzlichen Reiter (siehe `cms/localization.py` und
   `cms/panels.py`).
5. Datums- und Zahlenformate, die E-Mails an Patienten und die rechtlichen Seiten mit der Praxis
   prüfen.
