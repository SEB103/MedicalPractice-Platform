# Handbuch für die Praxis

[Dokumentation](README.md) · [English](../en/practice-guide.md)

Für das Praxisteam. Die Verwaltung liegt unter `https://<Ihre Domain>/cms/` und ist standardmäßig
deutsch; alle Mitarbeitenden können unter „Konto → Einstellungen → Sprache“ auf Englisch wechseln.
Die Bildschirmfotos zeigen die deutsche Verwaltung mit erfundenen Daten.

Auf jeder Seite öffnet **F1** oder der runde **?**-Knopf unten rechts die Hilfe zu dieser Seite.
„Hilfe → Praxishandbuch“ enthält alle Hilfekapitel auf einer Seite. Die Praxis kann diese Texte unter
„Texte der Website“ (Bereich `admin`) anpassen.

## Erste Anmeldung

1. Mit E-Mail und Passwort anmelden.
2. Beim ersten Mal den QR-Code mit einer Authenticator-App auf dem Telefon scannen und den
   6-stelligen Code eingeben. Die zehn Ersatzcodes notieren und sicher aufbewahren.
3. Spätere Anmeldungen fragen nach dem aktuellen Code aus der App.

Telefon verloren: Die Praxisleitung setzt den zweiten Faktor unter „Benutzer“ zurück
(„2FA zurücksetzen“).

## Einrichtung der Praxis (Praxisleitung)

Die Startseite zeigt „Einrichtung der Praxis“, bis alle Schritte erledigt sind:

![Startseite der Verwaltung mit Einrichtungs-Checkliste](../images/admin/admin-home.png)

1. **Namen**: Name der Praxis und der Ärztin oder des Arztes („Einstellungen → Texte der Website“,
   Bereich „brand“).
2. **Kontakt**: Adresse, Telefon und E-Mail („Einstellungen → Kontakt“).
3. **Website**: Startseite und „Über mich“. Leere Felder und Texte in eckigen Klammern bleiben auf
   der Website verborgen.
4. **Sprechzeiten**: die regelmäßigen Zeiten der Woche; bei Bedarf Schließzeiten und abweichende
   Sprechzeiten („Praxis-Einstellungen“). Bei Schließzeiten lesen alle Besucher den „Text für die
   Website“; private Gründe gehören in „Interne Notiz“. In den Terminregeln unter „Feiertage von“ das
   Bundesland wählen: gesetzliche Feiertage bleiben dann von selbst frei. Feiertage einzelner
   Gemeinden tragen Sie als Schließzeit ein.
5. **Terminarten**: mindestens eine buchbare Terminart mit ihrer Dauer.
6. **Rechtliche Seiten**: jeden Platzhalter „[… ergänzen]“ ersetzen, die Texte prüfen lassen und
   „Von der Praxis geprüft am“ eintragen. Ohne das zeigt die Website Entwürfe und wird nicht
   für Suchmaschinen freigegeben.
7. **Konto für den Empfang**: für jedes Teammitglied ein Konto mit der Rolle „Empfang“ anlegen.
8. **Zwei-Faktor-Anmeldung**: alle Mitarbeitenden richten sie bei der ersten Anmeldung ein.

**Kontaktformular (freiwillig, anfangs aus)**: Die Datenschutzerklärung braucht zuerst einen geprüften
Abschnitt „Kontaktformular“; neue Installationen enthalten eine Vorlage dafür, in bestehende Seiten
tragen Sie ihn selbst ein. Danach unter „Einstellungen → Kontaktformular“ einschalten.

Prüfen Sie außerdem die Terminregeln (Raster, Pause, wie weit im Voraus, Erinnerungen) und die
Inhalte der Website (Startseite, Über mich, Erstbesuch, FAQ, Farben).

**E-Mails und Erinnerungen** („Einstellungen → Nachrichten und Erinnerungen“, Praxisleitung):

- **Postfach**: Die Website schreibt aus dem Postfach des Servers oder aus Ihrem eigenen (Google Workspace,
  Microsoft 365 oder ein anderer Anbieter). Absenderadresse und Passwort eintragen, dann „Speichern und
  Test-E-Mail senden“. Google verlangt ein App-Passwort; Microsoft schafft die Anmeldung mit Passwort
  schrittweise ab. Mit dem Anbieter brauchen Sie einen Vertrag zur Auftragsverarbeitung, ein privates
  Postfach reicht nicht.
- **Was verschickt wird**: E-Mails zu Entscheidungen, zur Warteliste und Erinnerungen lassen sich einzeln
  ausschalten. Wer dann keine E-Mail bekommt, steht in der Anrufliste. E-Mails zum Konto selbst (Adresse
  bestätigen, neues Passwort) bleiben immer an.
- **Erinnerungen per Telefon oder SMS** sind anfangs aus.

**Suchmaschinen**: Unter dem Treffer steht je Seite eine kurze Beschreibung. Ändern können Sie sie unter
„Einstellungen → Texte der Website“ (Bereich `seo`), am besten in höchstens 160 Zeichen.

## Tägliche Arbeit

- **Übersicht**: offene Anfragen und neue Registrierungen, heutige Termine, „Tagesliste drucken“.
- **Terminanfragen**: Anfragen bestätigen oder ablehnen; der Patient erhält in beiden Fällen eine
  E-Mail. Bei „Verschiebung angefragt“ bleibt der bisherige Termin gebucht: Bestätigen sagt ihn ab,
  Ablehnen lässt ihn bestehen.
- **Kalender**: die Woche auf einen Blick; auf eine freie Zeit klicken, um einen Termin einzutragen
  (zum Beispiel nach einem Anruf) oder Zeit zu blockieren.
- **Termin eintragen oder verschieben**: Tag wählen und auf eine freie Zeit klicken, auch noch für
  heute. Ausnahmen, etwa außerhalb der Sprechzeit, tragen Sie direkt im Feld darunter ein.
- **Anrufliste**: Patienten, die etwas erfahren müssen und keine E-Mail bekommen, weil sie ausgeschaltet
  ist, nicht verschickt werden konnte oder keine bestätigte Adresse vorliegt. Mit eingeschalteten
  Erinnerungen per Telefon oder SMS stehen dort am letzten Arbeitstag davor auch die Patienten, die daran
  erinnert werden möchten. Am besten auf dem Diensttelefon öffnen: „Anrufen“ wählt, „SMS“ öffnet eine
  fertige Nachricht ohne Namen und Terminart, die Sie selbst absenden. Danach „Erledigt“.
- **Terminerinnerungen** gehen nur an Patienten, die ausdrücklich zugestimmt haben: bei der
  Registrierung, in ihren Einstellungen oder gegenüber der Praxis. Im letzten Fall kreuzen Sie das Feld in
  der Patientenakte an; Datum und Weg werden als Nachweis gespeichert. Widerruft jemand, entfernen Sie den
  Haken. In der Datenschutzerklärung braucht es dazu den Abschnitt „Terminerinnerungen“ (in der Vorlage
  enthalten, in bestehenden Seiten selbst ergänzen).
- **Nicht erschienen**: nach dem Termin am Termin vermerken; ein Versehen lässt sich dort wieder
  zurücknehmen. Der Patient erhält dazu keine E-Mail.
- **Wiederkehrende Blockierungen** („Praxis-Einstellungen“, Praxisleitung): Zeit ohne Online-Buchung
  jede Woche oder alle zwei Wochen, etwa für eine Teambesprechung. Das Team kann dort weiterhin
  Termine eintragen. Bereits gebuchte Termine bleiben bestehen; beim Speichern sehen Sie, welche es
  betrifft. Das gilt ebenso für Feiertage. Ist die Praxis an einem Feiertag geöffnet, tragen Sie
  abweichende Sprechzeiten ein.
- **Warteliste**: Patienten tragen sich auf der Website selbst ein. Wird eine Zeit frei, schreibt das
  System so viele Wartende an, wie dort Platz haben, die ältesten Einträge zuerst; nach vier Stunden sind
  die nächsten an der Reihe. Die Anfrage bestätigen Sie wie jede andere. Wer wartet, steht in der
  Patientenakte.
- **Nachrichten** (nur mit eingeschaltetem Kontaktformular): Besucher schreiben über die Kontaktseite.
  Nachricht öffnen, telefonisch oder per E-Mail antworten, „Als erledigt markieren“. Die Praxis erhält
  dazu eine E-Mail ohne Namen und Text an ihre Adresse unter „Kontakt“. Jeder kann jeden Namen
  eintragen: Geben Sie aufgrund einer Nachricht keine Auskunft über Patienten. Erledigte Nachrichten
  werden nach 90 Tagen gelöscht (einstellbar), offene bleiben.
- **Patienten → neue Registrierungen**: neue Patienten prüfen und freigeben oder das Konto mit einer
  vorhandenen Patientenakte verbinden.
- **Patient sperren**: beendet Anmeldung und Online-Buchung; auf Wunsch werden zukünftige Termine
  abgesagt. „Sperre aufheben“ macht das rückgängig (beides Praxisleitung). Eine versehentlich
  abgelehnte Registrierung öffnet „Registrierung erneut prüfen“ wieder.
- **Neuigkeiten**: was Patienten seit Ihrem letzten Besuch getan haben; auf Wunsch
  Desktop-Benachrichtigungen.
- **Berichte → Statistik** (Praxisleitung): Termine je Monat und Terminart – stattgefunden, nicht
  erschienen, abgesagt, abgelehnt, nicht beantwortet, online oder von der Praxis eingetragen; auch als
  CSV-Datei für Excel. Nur Summen, keine Namen. Ein verschobener Termin zählt einmal. Gelöschte Termine
  fehlen: Mit einer Löschfrist in den Terminregeln die Datei rechtzeitig speichern.

![Wochenkalender](../images/admin/admin-calendar.png)

![Hilfe zur aktuellen Seite](../images/admin/admin-help.png)

## Anfragen von Patienten zu ihren Daten (Praxisleitung)

- **Datenauskunft** (Art. 15 DSGVO): Auf der Seite des Patienten lädt „Datenauskunft“ alles
  Gespeicherte herunter. Sicher übergeben.
- **Löschung** (Art. 17 DSGVO): „Patient löschen …“ entfernt Akte, Konto und Termine, nachdem Sie den
  Nachnamen eingegeben haben; künftige Termine werden mit der üblichen E-Mail abgesagt. Vorher
  gesetzliche Aufbewahrungspflichten prüfen. Das lässt sich nicht rückgängig machen.
- **Nachrichten aus dem Kontaktformular** gehören zu keiner Patientenakte: unter „Nachrichten“ nach dem
  Namen suchen und sie bei Auskunft oder Löschung ebenfalls berücksichtigen.

## Regeln für alle

- Nie Befunde, Diagnosen oder andere Gesundheitsangaben in Notizen oder Freitextfelder schreiben.
- Das eigene Konto nutzen; Zugangsdaten nie teilen.
- An gemeinsam genutzten Computern abmelden. Die Verwaltung meldet nach 60 Minuten ohne Aktivität
  automatisch ab.
- Nie Dokumente mit Patientendaten auf die Website hochladen (das Formular zum Erstbesuch muss leer
  sein).
