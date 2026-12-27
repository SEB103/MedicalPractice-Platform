"""Starting texts for the legal pages, structured after the German/EU requirements (Stand 12/2026).

They describe what this software really does; everything only the practice can know is a visible
"[… ergänzen]" placeholder. They are not legal advice: the practice has to complete them and have
them checked before go-live (``LegalPage.reviewed_at``). Retention periods match
``patients.retention``.
"""

from patients.retention import UNAPPROVED_DAYS, UNCONFIRMED_DAYS

BASIS_TREATMENT = (
    "Art. 6 Abs. 1 lit. b DSGVO (Anbahnung und Durchführung des Behandlungsvertrags) und, soweit "
    "Gesundheitsdaten betroffen sind, Art. 9 Abs. 2 lit. h DSGVO i. V. m. § 22 Abs. 1 Nr. 1 lit. b BDSG"
)

TEMPLATES: dict[str, dict] = {
    "impressum": {
        "title": "Impressum",
        "intro": "Angaben nach § 5 Digitale-Dienste-Gesetz (DDG).",
        "sections": [
            (
                "Anbieter",
                "[Vor- und Nachname, akademischer Grad, Praxisname und ladungsfähige Anschrift (kein "
                "Postfach) ergänzen. Bei Berufsausübungsgemeinschaft oder MVZ zusätzlich Rechtsform, "
                "vertretungsberechtigte Personen und gegebenenfalls Register und Registernummer.]",
            ),
            (
                "Kontakt",
                "Telefon: [ergänzen] · E-Mail: [ergänzen]. Bitte senden Sie Befunde und andere "
                "Gesundheitsdaten nicht per unverschlüsselter E-Mail.",
            ),
            (
                "Berufsrechtliche Angaben",
                "Gesetzliche Berufsbezeichnung: Ärztin/Arzt [Zutreffendes wählen], verliehen in "
                "[Staat ergänzen]. Facharztbezeichnung: [ergänzen]. Zuständige Kammer: [Name, "
                "Anschrift und Website der Landesärztekammer ergänzen]. Es gelten das Heilberufe- "
                "bzw. Kammergesetz des Landes [ergänzen] und die Berufsordnung der [Kammer ergänzen], "
                "abrufbar unter [Link ergänzen].",
            ),
            (
                "Kassenärztliche Vereinigung",
                "[Zuständige Kassenärztliche Vereinigung mit Anschrift ergänzen – nur bei "
                "Kassenzulassung, sonst Abschnitt löschen.]",
            ),
            (
                "Berufshaftpflichtversicherung",
                "[Name und Anschrift des Versicherers sowie räumlichen Geltungsbereich (z. B. "
                "Deutschland) ergänzen – Angabe nach § 2 Abs. 1 Nr. 11 DL-InfoV.]",
            ),
            (
                "Umsatzsteuer",
                "Ärztliche Heilbehandlungen sind nach § 4 Nr. 14 UStG von der Umsatzsteuer befreit. "
                "[Umsatzsteuer-Identifikationsnummer nach § 27a UStG nur ergänzen, wenn vorhanden.]",
            ),
            (
                "Verbraucherstreitbeilegung",
                "Wir sind nicht verpflichtet und nicht bereit, an Streitbeilegungsverfahren vor einer "
                "Verbraucherschlichtungsstelle teilzunehmen. [Prüfen: Die Angabe ist nach § 36 VSBG "
                "nur bei mehr als zehn Beschäftigten Pflicht. Die frühere EU-Plattform zur "
                "Online-Streitbeilegung wurde am 20. Juli 2025 eingestellt und wird nicht mehr "
                "verlinkt.]",
            ),
            (
                "Inhaltlich verantwortlich",
                "[Nur bei journalistisch-redaktionellen Inhalten (z. B. Praxis-Blog): Name und "
                "Anschrift nach § 18 Abs. 2 MStV ergänzen, sonst Abschnitt löschen.]",
            ),
        ],
    },
    "datenschutz": {
        "title": "Datenschutzerklärung",
        "intro": "Informationen nach Art. 13 DSGVO zur Website und zum Patientenportal.",
        "sections": [
            (
                "Verantwortlicher",
                "[Name, Praxisname, Anschrift, Telefon und E-Mail des Verantwortlichen ergänzen.]",
            ),
            (
                "Datenschutzbeauftragte/r",
                "[Kontakt ergänzen, falls benannt (Pflicht u. a., wenn mindestens 20 Personen ständig "
                "personenbezogene Daten automatisiert verarbeiten). Sonst ersetzen durch: Eine "
                "Benennungspflicht besteht nicht; Ansprechpartner ist der Verantwortliche.]",
            ),
            (
                "Aufruf der Website",
                "Beim Aufruf verarbeitet der Server technisch notwendige Daten: IP-Adresse, Datum "
                "und Uhrzeit, aufgerufene Adresse, Statuscode, übertragene Datenmenge und "
                "Browserkennung. Zweck ist die Auslieferung und die Sicherheit der Website; "
                "Rechtsgrundlage ist Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse am sicheren "
                "Betrieb). Diese Protokolle werden nach [Anzahl Tage mit dem Hoster abstimmen und "
                "ergänzen] gelöscht.",
            ),
            (
                "Hosting und E-Mail-Versand",
                "Website und Patientenportal werden bei [Hoster, Anschrift, Serverstandort in der EU "
                "ergänzen] betrieben, E-Mails über [E-Mail-Anbieter ergänzen] versendet. Mit beiden "
                "besteht ein Vertrag zur Auftragsverarbeitung nach Art. 28 DSGVO.",
            ),
            (
                "Cookies und Speicher im Browser",
                "Wir verwenden nur technisch notwendige Cookies und Speichereinträge: für die "
                "Anmeldung, zum Schutz von Formularen und für die gewählte Darstellung. Dafür ist "
                "nach § 25 Abs. 2 Nr. 2 TDDDG keine Einwilligung erforderlich, deshalb gibt es kein "
                "Cookie-Banner. Analyse- und Werbedienste, Schriftarten von fremden Servern und "
                "eingebettete Inhalte Dritter setzen wir nicht ein; Kartenlinks öffnen den "
                "Kartendienst erst nach Ihrem Klick. Termin- und Gesundheitsdaten werden nicht im "
                "Browser gespeichert. Die vollständige Liste mit Zweck und Speicherdauer steht unter "
                "„Cookies & Speicher“.",
            ),
            (
                "Kontakt per Telefon oder E-Mail",
                f"Wenn Sie uns kontaktieren, verarbeiten wir Ihre Angaben, um Ihr Anliegen zu "
                f"bearbeiten. Rechtsgrundlage: {BASIS_TREATMENT}. E-Mails werden in der Regel "
                f"unverschlüsselt übertragen.",
            ),
            (
                "Kontaktformular",
                f"Über das Kontaktformular verarbeiten wir Name, Telefonnummer oder E-Mail-Adresse, Thema und "
                f"Ihre Nachricht, um Ihr Anliegen zu bearbeiten. Bitte machen Sie dort keine Angaben zu Ihrer "
                f"Gesundheit. Rechtsgrundlage: {BASIS_TREATMENT}. Die Nachricht ist nur für das Praxisteam "
                f"sichtbar und wird 90 Tage nach der Bearbeitung gelöscht. [Prüfen: Abschnitt nur behalten, "
                f"wenn das Kontaktformular eingeschaltet ist, und die Frist an die Einstellung anpassen.]",
            ),
            (
                "Registrierung im Patientenportal",
                f"Für ein Konto verarbeiten wir Name, Geburtsdatum, E-Mail-Adresse und Passwort (nur "
                f"als nicht umkehrbarer Hash) sowie freiwillig Telefonnummer und Anschrift. Die "
                f"Praxis prüft jede Registrierung, bevor online Termine angefragt werden können. "
                f"Hat die Praxis Sie eingeladen, wird das Konto mit Ihrer bestehenden Patientenakte "
                f"verbunden. Rechtsgrundlage: {BASIS_TREATMENT}. Wir speichern, wann und in welcher "
                f"Fassung Sie diese Hinweise zur Kenntnis genommen haben (Art. 5 Abs. 2 DSGVO).",
            ),
            (
                "Online-Terminvereinbarung",
                f"Für Terminanfragen und Termine verarbeiten wir Datum, Uhrzeit, Art des Termins, "
                f"Status und gegebenenfalls einen Hinweis der Praxis. Diese Angaben können "
                f"Rückschlüsse auf Ihre Gesundheit zulassen; sichtbar sind sie nur für Sie und das "
                f"Praxisteam. Rechtsgrundlage: {BASIS_TREATMENT}. Termine werden Teil der "
                f"Behandlungsdokumentation. Tragen Sie sich auf die Warteliste ein, speichern wir dazu "
                f"Terminart und Zeitraum, um Ihnen freie Zeiten per E-Mail zu melden.",
            ),
            (
                "E-Mail-Benachrichtigungen",
                "Wir senden E-Mails zur Bestätigung Ihrer Adresse, zur Freigabe Ihres Kontos, zu "
                "Terminbestätigungen, Änderungen und Absagen. Die E-Mails nennen weder Ihren Namen "
                "noch die Art des Termins; angehängte Kalenderdateien (.ics) enthalten Datum, Uhrzeit "
                "und Praxisanschrift.",
            ),
            (
                "Terminerinnerungen",
                "An Ihren Termin erinnern wir Sie per E-Mail, Telefon oder SMS nur, wenn Sie dem "
                "jeweiligen Weg ausdrücklich zugestimmt haben (Art. 6 Abs. 1 lit. a und Art. 9 Abs. 2 "
                "lit. a DSGVO). Die Einwilligung ist freiwillig; Termine können Sie genauso ohne sie "
                "vereinbaren. Sie können sie jederzeit mit Wirkung für die Zukunft widerrufen: in den "
                "Einstellungen des Patientenportals oder formlos bei der Praxis. Als Nachweis speichern "
                "wir, wann und auf welchem Weg Sie eingewilligt haben (Art. 7 Abs. 1 DSGVO).",
            ),
            (
                "Empfänger",
                "Zugriff hat nur das Praxisteam, soweit es für die jeweilige Aufgabe erforderlich "
                "ist; alle unterliegen der Schweigepflicht (§ 203 StGB). Weitere Empfänger sind nur "
                "die oben genannten Auftragsverarbeiter. Eine Übermittlung in Länder außerhalb der "
                "EU bzw. des EWR findet nicht statt. [Prüfen, ob ein Dienstleister Daten außerhalb "
                "der EU verarbeitet.]",
            ),
            (
                "Speicherdauer",
                f"Registrierungen mit nicht bestätigter E-Mail-Adresse löschen wir nach "
                f"{UNCONFIRMED_DAYS} Tagen automatisch, nicht freigegebene oder abgelehnte "
                f"Registrierungen nach {UNAPPROVED_DAYS} Tagen. Löschen Sie Ihr Konto, entfernen wir "
                f"die Anmeldedaten sofort; offene Termine werden abgesagt. Wartelisten-Einträge löschen wir "
                f"30 Tage nach dem Ende ihres Zeitraums. Die Patientenakte "
                f"einschließlich Terminverlauf bewahren wir nach § 630f Abs. 3 BGB grundsätzlich zehn "
                f"Jahre nach Abschluss der Behandlung auf, soweit nicht andere Vorschriften längere "
                f"Fristen vorsehen. In Sicherungskopien bleiben gelöschte Daten bis zu [Frist mit der "
                f"Technik abstimmen und ergänzen – Voreinstellung: 14 Tage, mit verschlüsselter Kopie "
                f"außerhalb des Servers 6 Monate] erhalten und werden dann mit der Kopie gelöscht.",
            ),
            (
                "Ihre Rechte",
                "Sie haben das Recht auf Auskunft (Art. 15), Berichtigung (Art. 16), Löschung "
                "(Art. 17), Einschränkung der Verarbeitung (Art. 18) und Datenübertragbarkeit "
                "(Art. 20 DSGVO) sowie das Recht, Verarbeitungen auf Grundlage berechtigter "
                "Interessen zu widersprechen (Art. 21 DSGVO). Gesetzliche Aufbewahrungspflichten "
                "können einer Löschung entgegenstehen. Ihr Konto können Sie im Patientenportal "
                "selbst löschen.",
            ),
            (
                "Beschwerderecht",
                "Sie können sich bei einer Datenschutz-Aufsichtsbehörde beschweren, insbesondere in "
                "dem Land Ihres Wohnorts oder des Praxissitzes. Für die Praxis zuständig ist [Name und "
                "Anschrift der Landesdatenschutzbehörde ergänzen].",
            ),
            (
                "Pflichtangaben und automatisierte Entscheidungen",
                "Die Pflichtfelder der Registrierung sind für das Online-Konto erforderlich. Ohne "
                "Konto können Sie Termine weiterhin telefonisch vereinbaren. Eine automatisierte "
                "Entscheidungsfindung einschließlich Profiling (Art. 22 DSGVO) findet nicht statt.",
            ),
            ("Stand", "Stand: [Datum ergänzen]. Wir passen diese Hinweise an, wenn sich die Verarbeitung ändert."),
        ],
    },
    "patientendatenschutz": {
        "title": "Patienteninformation zum Datenschutz",
        "intro": "Informationen nach Art. 13 DSGVO zur Behandlung in der Praxis.",
        "sections": [
            (
                "Verantwortlicher",
                "[Name, Praxisname, Anschrift und Kontakt ergänzen; gegebenenfalls Datenschutzbeauftragte/r.]",
            ),
            (
                "Zwecke und Rechtsgrundlagen",
                f"Wir verarbeiten Ihre Daten für Ihre Behandlung, deren Dokumentation und die "
                f"Abrechnung. Rechtsgrundlage: {BASIS_TREATMENT}, § 630f BGB sowie bei gesetzlich "
                f"Versicherten die §§ 294 ff. SGB V. [Weitere Zwecke, z. B. Recall-Erinnerungen mit "
                f"Einwilligung, prüfen und ergänzen.]",
            ),
            (
                "Empfänger",
                "Daten geben wir nur weiter, wenn eine gesetzliche Grundlage besteht oder Sie "
                "eingewilligt haben, z. B. an mit- oder weiterbehandelnde Ärztinnen und Ärzte, "
                "Labore, die Kassenärztliche Vereinigung, Krankenkassen oder private "
                "Verrechnungsstellen. [Konkrete Empfänger der Praxis ergänzen.]",
            ),
            (
                "Speicherdauer",
                "Die Behandlungsdokumentation bewahren wir nach § 630f Abs. 3 BGB grundsätzlich zehn "
                "Jahre nach Abschluss der Behandlung auf. [Längere Fristen nach Spezialvorschriften, "
                "z. B. Strahlenschutzrecht, prüfen und ergänzen.]",
            ),
            (
                "Ihre Rechte",
                "Sie haben die Rechte aus Art. 15 bis 21 DSGVO sowie das Recht auf Einsicht in Ihre "
                "Patientenakte nach § 630g BGB. Eine erteilte Einwilligung können Sie jederzeit für "
                "die Zukunft widerrufen.",
            ),
            (
                "Beschwerderecht",
                "Zuständige Aufsichtsbehörde: [Name und Anschrift der Landesdatenschutzbehörde ergänzen].",
            ),
        ],
    },
    "barrierefreiheit": {
        "title": "Erklärung zur Barrierefreiheit",
        "intro": "Website und Online-Terminvereinbarung der Praxis.",
        "sections": [
            (
                "Geltungsbereich",
                "Diese Erklärung gilt für die Website und das Patientenportal einschließlich der "
                "Online-Terminvereinbarung. [Prüfen: Nach dem Barrierefreiheitsstärkungsgesetz "
                "(BFSG) Pflicht, wenn die Praxis kein Kleinstunternehmen ist – also mindestens zehn "
                "Beschäftigte oder mehr als 2 Mio. € Jahresumsatz hat; sonst freiwillige Angabe.]",
            ),
            (
                "Stand der Vereinbarkeit",
                "Die Website orientiert sich an der WCAG 2.1, Stufe AA, und der EN 301 549: "
                "Bedienung per Tastatur, sichtbarer Fokus, Textalternativen, ausreichende Kontraste, "
                "skalierbare Schrift sowie Hell- und Dunkelmodus. Bekannte Einschränkungen: [nach "
                "Prüfung ergänzen].",
            ),
            (
                "Alternativen",
                "Termine können Sie jederzeit auch telefonisch vereinbaren: [Telefonnummer und "
                "Telefonzeiten ergänzen].",
            ),
            (
                "Feedback und Kontakt",
                "Wenn Ihnen Barrieren auffallen, schreiben Sie uns bitte an [E-Mail ergänzen] oder "
                "rufen Sie an. Wir antworten innerhalb von [Frist ergänzen].",
            ),
            (
                "Marktüberwachung",
                "Zuständig ist die Marktüberwachungsstelle der Länder für die Barrierefreiheit von "
                "Produkten und Dienstleistungen (MLBF). [Aktuelle Anschrift prüfen und ergänzen.]",
            ),
            (
                "Erstellung",
                "Erstellt am [Datum ergänzen] auf Grundlage einer [Selbstbewertung/externen Prüfung – ergänzen].",
            ),
        ],
    },
}


def stream_value(slug: str) -> list[tuple[str, dict]]:
    """Sections of a template as StreamField input."""
    return [("section", {"heading": h, "text": t}) for h, t in TEMPLATES[slug]["sections"]]
