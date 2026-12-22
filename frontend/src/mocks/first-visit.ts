import { reactive } from 'vue'

export interface FirstVisitContent {
  hint: string
  form: { label: string; url: string; sizeKb: number } | null
}
// Reactive so that the CMS setting "Erstbesuch" (real API mode) replaces the demo text.
export const firstVisit = reactive<FirstVisitContent>({
  hint:
    'Bitte kommen Sie zu Ihrem ersten Termin 15 Minuten früher. Bringen Sie Ihre Versichertenkarte, ' +
    'einen aktuellen Medikamentenplan und vorhandene Befunde mit. Den Anamnesebogen können Sie vorab ' +
    'herunterladen, ausdrucken und ausgefüllt mitbringen oder in der Praxis ausfüllen. Bitte senden ' +
    'Sie den ausgefüllten Bogen nicht per E-Mail.',
  form: null,
})
