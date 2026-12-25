import { reactive } from 'vue'
import type { Language } from '../i18n'
import type { PracticeTheme } from '../types/domain'
// Option labels are text keys (i18n/catalog); components translate them with t().
export const themes = [
  { labelKey: 'demo.theme.hausarzt', value: 'hausarzt' },
  { labelKey: 'demo.theme.psychiatry', value: 'psychiatry' },
  { labelKey: 'demo.theme.gemeinschaft', value: 'gemeinschaft' },
]
export const modes = [
  { labelKey: 'common.display.light', value: 'light' },
  { labelKey: 'common.display.dark', value: 'dark' },
  { labelKey: 'common.display.system', value: 'system' },
]
export interface DemoPractice {
  specialty: string
  headline: string
  intro: string
  primary: string
  darkPrimary: string
  services: {
    id: string
    title: string
    icon: string
    description: string
    durationMinutes: number
  }[]
}
// Fictional demo practices (German original; English translation below).
const german: Record<PracticeTheme, DemoPractice> = {
  hausarzt: {
    specialty: 'Privatpraxis für Allgemeinmedizin',
    headline: 'Medizin mit Zeit. Für Sie.',
    intro:
      'Zuhören, verstehen und gemeinsam den nächsten Schritt gehen. Persönliche hausärztliche Begleitung in einer ruhigen Atmosphäre.',
    primary: '#356653',
    darkPrimary: '#9fd1ba',
    services: [
      {
        title: 'Hausärztliche Beratung',
        id: 'service-1',
        durationMinutes: 30,
        icon: 'favorite_border',
        description:
          'Raum für Ihre Fragen und eine gemeinsame Einordnung Ihrer gesundheitlichen Anliegen.',
      },
      {
        title: 'Vorsorge & Prävention',
        id: 'service-2',
        durationMinutes: 45,
        icon: 'health_and_safety',
        description: 'Individuelle Beratung zu Vorsorge und gesundheitsbewusster Lebensgestaltung.',
      },
      {
        title: 'Diagnostik',
        id: 'service-3',
        durationMinutes: 30,
        icon: 'monitor_heart',
        description:
          'Eine sorgfältige Anamnese bildet die Grundlage für die Planung weiterer Untersuchungen.',
      },
      {
        title: 'Langfristige Begleitung',
        id: 'service-4',
        durationMinutes: 30,
        icon: 'spa',
        description:
          'Kontinuierliche persönliche Betreuung und gemeinsam abgestimmte nächste Schritte.',
      },
    ],
  },
  psychiatry: {
    specialty: 'Privatpraxis für Psychiatrie & Psychotherapie',
    headline: 'Ein geschützter Raum. Für Ihren nächsten Schritt.',
    intro:
      'Mit Ruhe, Offenheit und einem aufmerksamen Blick auf Ihre persönliche Situation. Gemeinsam finden wir Orientierung.',
    primary: '#725271',
    darkPrimary: '#d9b5da',
    services: [
      {
        title: 'Psychiatrisches Erstgespräch',
        id: 'service-5',
        durationMinutes: 60,
        icon: 'forum',
        description:
          'Ein erstes Kennenlernen mit Zeit für Ihre aktuelle Situation und Ihre Fragen.',
      },
      {
        title: 'Psychotherapeutische Beratung',
        id: 'service-6',
        durationMinutes: 50,
        icon: 'psychology',
        description:
          'Ein vertraulicher Rahmen, um Belastungen zu verstehen und Perspektiven zu entwickeln.',
      },
      {
        title: 'Verlaufsgespräch',
        id: 'service-7',
        durationMinutes: 30,
        icon: 'timeline',
        description:
          'Gemeinsam betrachten wir den bisherigen Verlauf und besprechen weitere Schritte.',
      },
      {
        title: 'Stabilisierung & Begleitung',
        id: 'service-8',
        durationMinutes: 45,
        icon: 'self_improvement',
        description: 'Individuelle Unterstützung in herausfordernden Lebensphasen.',
      },
    ],
  },
  gemeinschaft: {
    specialty: 'Persönliche medizinische Versorgung',
    headline: 'Gut begleitet. In jeder Lebensphase.',
    intro:
      'Klare Abläufe, persönliche Gespräche und Medizin mit Augenmaß. Dr. Anna Linden ist Ihre feste Ansprechpartnerin.',
    primary: '#3d5e7c',
    darkPrimary: '#aacce8',
    services: [
      {
        title: 'Ärztliche Sprechstunde',
        id: 'service-9',
        durationMinutes: 30,
        icon: 'medical_services',
        description: 'Persönliche Beratung zu Ihren gesundheitlichen Anliegen.',
      },
      {
        title: 'Gesundheitsvorsorge',
        id: 'service-10',
        durationMinutes: 45,
        icon: 'verified_user',
        description: 'Vorausschauende Planung individueller Vorsorge.',
      },
      {
        title: 'Befundbesprechung',
        id: 'service-11',
        durationMinutes: 20,
        icon: 'description',
        description: 'Zeit für verständliche Erläuterungen und offene Fragen.',
      },
      {
        title: 'Nachsorge',
        id: 'service-12',
        durationMinutes: 30,
        icon: 'autorenew',
        description: 'Verlässliche Begleitung im weiteren Behandlungsverlauf.',
      },
    ],
  },
}
type PracticeTexts = Pick<DemoPractice, 'specialty' | 'headline' | 'intro'> & {
  /** [title, description] per service, same order as the German list */
  services: [string, string][]
}
const englishTexts: Record<PracticeTheme, PracticeTexts> = {
  hausarzt: {
    specialty: 'Private practice for general medicine',
    headline: 'Medicine that takes time. For you.',
    intro:
      'Listening, understanding and taking the next step together. Personal family-doctor care in a calm atmosphere.',
    services: [
      ['General practice consultation', 'Room for your questions and a shared assessment of your health concerns.'],
      ['Check-ups & prevention', 'Individual advice on check-ups and a health-conscious way of life.'],
      ['Diagnostics', 'A careful medical history is the basis for planning further examinations.'],
      ['Long-term care', 'Continuous personal care and next steps agreed together.'],
    ],
  },
  psychiatry: {
    specialty: 'Private practice for psychiatry & psychotherapy',
    headline: 'A safe space. For your next step.',
    intro:
      'With calm, openness and close attention to your personal situation. Together we find orientation.',
    services: [
      ['Initial psychiatric consultation', 'Getting to know each other, with time for your current situation and your questions.'],
      ['Psychotherapeutic counselling', 'A confidential setting to understand strain and develop perspectives.'],
      ['Follow-up consultation', 'Together we look at how things have gone so far and discuss further steps.'],
      ['Stabilisation & support', 'Individual support in challenging phases of life.'],
    ],
  },
  gemeinschaft: {
    specialty: 'Personal medical care',
    headline: 'Well supported. In every phase of life.',
    intro:
      'Clear processes, personal conversations and medicine with a sense of proportion. Dr. Anna Linden is your permanent contact.',
    services: [
      ['Medical consultation', 'Personal advice on your health concerns.'],
      ['Preventive care', 'Forward-looking planning of individual preventive care.'],
      ['Discussing findings', 'Time for clear explanations and open questions.'],
      ['Aftercare', 'Reliable support as treatment continues.'],
    ],
  },
}
function translated(texts: Record<PracticeTheme, PracticeTexts>): Record<PracticeTheme, DemoPractice> {
  const themesInOrder = Object.keys(german) as PracticeTheme[]
  return Object.fromEntries(
    themesInOrder.map((theme) => {
      const base = german[theme]
      const { services, ...practiceTexts } = texts[theme]
      return [
        theme,
        {
          ...base,
          ...practiceTexts,
          services: base.services.map((service, i) => ({
            ...service,
            title: services[i]![0],
            description: services[i]![1],
          })),
        },
      ]
    }),
  ) as Record<PracticeTheme, DemoPractice>
}
export const practicesByLanguage: Record<Language, Record<PracticeTheme, DemoPractice>> = {
  de: german,
  en: translated(englishTexts),
}
/** Demo practices in the current language (see mocks/demo-language.ts). */
export const practices = reactive<Record<PracticeTheme, DemoPractice>>(structuredClone(german))
export function setPracticeLanguage(lang: Language): void {
  Object.assign(practices, structuredClone(practicesByLanguage[lang]))
}
/** No demo texts (real API mode); only the colours of the design variants stay. */
export function clearPractices(): void {
  for (const practice of Object.values(practices))
    Object.assign(practice, { specialty: '', headline: '', intro: '', services: [] })
}
/** All demo services in every language (stored demo appointments keep the title they were booked with). */
export function allDemoServices(): DemoPractice['services'] {
  return Object.values(practicesByLanguage).flatMap((byTheme) => Object.values(byTheme).flatMap((p) => p.services))
}
export const statusColors = {
  confirmed: 'green-9',
  pending: 'brown-8',
  cancelled: 'grey-7',
  completed: 'blue-grey-7',
  declined: 'red-9',
  no_show: 'red-9',
  expired: 'grey-7',
}
export const publicLinks = [
  { labelKey: 'nav.public.home', to: '/' },
  { labelKey: 'nav.public.services', to: '/leistungen' },
  { labelKey: 'nav.public.about', to: '/ueber-mich' },
  { labelKey: 'nav.public.practice', to: '/praxis' },
  { labelKey: 'nav.public.contact', to: '/kontakt' },
]
export const patientLinks = [
  { labelKey: 'nav.patient.overview', to: '/patient/overview', icon: 'space_dashboard' },
  { labelKey: 'nav.patient.appointments', to: '/patient/appointments', icon: 'event_note' },
  { labelKey: 'nav.patient.calendar', to: '/patient/calendar', icon: 'calendar_month' },
  { labelKey: 'nav.patient.profile', to: '/patient/profile', icon: 'person_outline' },
  { labelKey: 'nav.patient.settings', to: '/patient/settings', icon: 'tune' },
]
