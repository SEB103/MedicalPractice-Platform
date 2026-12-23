import { reactive } from 'vue'
import type { Language } from '../i18n'
// Fictional demo texts (German original; English translation below).
const german = {
  bookingSteps: [
    {
      title: 'Terminart wählen',
      text: 'Öffnen Sie die freien Termine und wählen Sie den passenden Anlass. Eine Anmeldung ist zum Ansehen nicht nötig.',
    },
    {
      title: 'Datum und Uhrzeit auswählen',
      text: 'Sehen Sie die nächsten freien Tage oder wählen Sie im Kalender. Die Dauer und Pausen werden berücksichtigt.',
    },
    {
      title: 'Anfrage prüfen',
      text: 'Prüfen Sie Ihre Auswahl. Erst zum Absenden benötigen Sie in dieser Demo einen freigegebenen Demoaccount.',
    },
    {
      title: 'Anfrage absenden und Status ansehen',
      text: 'Nach dem Demo-Login können Sie Ihre Auswahl fortsetzen. Eine gespeicherte Anfrage ist noch kein bestätigter Termin.',
    },
  ],
  faq: [
    {
      q: 'Wie vereinbare ich einen Termin?',
      a: 'Wählen Sie unter „Freie Termine“ zuerst die Terminart, dann Datum und Uhrzeit. Sie können freie Zeiten ohne Anmeldung ansehen. Prüfen Sie Ihre Auswahl und melden Sie sich erst zum Absenden als Demopatient an. Ihre Auswahl bleibt beim Wechsel zum Login erhalten. Die Anfrage wartet anschließend auf Bestätigung.',
    },
    {
      q: 'Warum wartet mein Account auf Freigabe?',
      a: 'Neue Accounts werden im vorgesehenen Ablauf zunächst durch die Praxis geprüft. Die endgültigen Regeln werden mit der Praxis abgestimmt. In der Demo können Sie sich alternativ mit dem freigegebenen Beispielaccount anmelden.',
    },
    {
      q: 'Kann ich einen Termin ändern?',
      a: 'Öffnen Sie die Termindetails. Zukünftige aktive Termine ab morgen können in dieser Demo abgesagt oder verschoben werden.',
    },
    {
      q: 'Was soll ich zum Besuch mitbringen?',
      a: 'Individuelle Vorbereitungshinweise ergänzt die Praxis. Hier bitte keine persönlichen Dokumente eingeben.',
    },
    {
      q: 'Wie erfolgt die Abrechnung?',
      a: 'Platzhalter für die geprüften Informationen der Privatpraxis zu Kosten und Erstattung.',
    },
    {
      q: 'Werden Daten an die Praxis gesendet?',
      a: 'Nein. Dieser Prototyp verwendet ausschließlich synthetische Daten und speichert den Demostand lokal in Ihrem Browser.',
    },
  ],
}
type PatientInformation = typeof german
const english: PatientInformation = {
  bookingSteps: [
    {
      title: 'Choose the appointment type',
      text: 'Open the free appointments and choose the right reason for your visit. You do not need to sign in to look.',
    },
    {
      title: 'Choose date and time',
      text: 'See the next free days or pick a day in the calendar. Duration and breaks are taken into account.',
    },
    {
      title: 'Check your request',
      text: 'Check your choice. Only to send it do you need an approved demo account in this demo.',
    },
    {
      title: 'Send the request and follow its status',
      text: 'After the demo sign-in you can continue with your choice. A saved request is not yet a confirmed appointment.',
    },
  ],
  faq: [
    {
      q: 'How do I make an appointment?',
      a: 'Under “Free appointments”, first choose the appointment type, then date and time. You can see free times without signing in. Check your choice and sign in as a demo patient only to send it. Your choice is kept while you switch to the sign-in. The request then waits for confirmation.',
    },
    {
      q: 'Why is my account waiting for approval?',
      a: 'In the intended process, the practice checks new accounts first. The final rules will be agreed with the practice. In the demo you can sign in with the approved sample account instead.',
    },
    {
      q: 'Can I change an appointment?',
      a: 'Open the appointment details. In this demo, future active appointments from tomorrow on can be cancelled or moved.',
    },
    {
      q: 'What should I bring to the visit?',
      a: 'The practice adds individual preparation notes. Please do not enter personal documents here.',
    },
    {
      q: 'How is billing handled?',
      a: 'Placeholder for the checked information of the private practice on costs and reimbursement.',
    },
    {
      q: 'Is data sent to the practice?',
      a: 'No. This prototype uses only synthetic data and stores the demo state locally in your browser.',
    },
  ],
}
const byLanguage: Record<Language, PatientInformation> = { de: german, en: english }
// Reactive so that FAQ entries loaded from the CMS (real API mode) replace these texts.
export const patientInformation = reactive<PatientInformation>(structuredClone(german))
export function setPatientInformationLanguage(lang: Language): void {
  Object.assign(patientInformation, structuredClone(byLanguage[lang]))
}
