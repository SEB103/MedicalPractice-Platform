import type { Language } from '../i18n'
import { setContentLanguage } from './content'
import { setFirstVisitLanguage } from './first-visit'
import { resetLegalPages } from './legal'
import { setPatientInformationLanguage } from './patient-information'
import { setPracticeLanguage } from './practice'

/** Switch the built-in demo data (and the fallbacks under CMS content) to `lang`. */
export function applyDemoLanguage(lang: Language): void {
  setPracticeLanguage(lang)
  setContentLanguage(lang)
  setPatientInformationLanguage(lang)
  setFirstVisitLanguage(lang)
  resetLegalPages()
}
