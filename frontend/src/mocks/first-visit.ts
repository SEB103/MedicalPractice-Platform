import { reactive } from 'vue'
import type { Language } from '../i18n'

export interface FirstVisitContent {
  hint: string
  form: { label: string; url: string; sizeKb: number } | null
}
const hints: Record<Language, string> = {
  de:
    'Bitte kommen Sie zu Ihrem ersten Termin 15 Minuten früher. Bringen Sie Ihre Versichertenkarte, ' +
    'einen aktuellen Medikamentenplan und vorhandene Befunde mit. Den Anamnesebogen können Sie vorab ' +
    'herunterladen, ausdrucken und ausgefüllt mitbringen oder in der Praxis ausfüllen. Bitte senden ' +
    'Sie den ausgefüllten Bogen nicht per E-Mail.',
  en:
    'Please arrive 15 minutes early for your first appointment. Bring your insurance card, a current ' +
    'medication plan and any existing findings. You can download the medical history form in advance, ' +
    'print it and bring it filled in, or fill it in at the practice. Please do not send the completed ' +
    'form by e-mail.',
}
// Reactive so that the CMS setting "Erstbesuch" (real API mode) replaces the demo text.
export const firstVisit = reactive<FirstVisitContent>({ hint: hints.de, form: null })
export function setFirstVisitLanguage(lang: Language): void {
  Object.assign(firstVisit, { hint: hints[lang], form: null })
}
