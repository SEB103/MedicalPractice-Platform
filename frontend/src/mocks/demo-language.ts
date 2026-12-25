import { apiMode } from '../config/api'
import type { Language } from '../i18n'
import { clearContent, setContentLanguage } from './content'
import { firstVisit, setFirstVisitLanguage } from './first-visit'
import { legalPages, resetLegalPages } from './legal'
import { patientInformation, setPatientInformationLanguage } from './patient-information'
import { clearPractices, setPracticeLanguage } from './practice'

/** Switch the built-in demo data to `lang`. A real website starts empty: its content comes only from the CMS. */
export function applyDemoLanguage(lang: Language): void {
  if (apiMode) return clearDemoData()
  setPracticeLanguage(lang)
  setContentLanguage(lang)
  setPatientInformationLanguage(lang)
  setFirstVisitLanguage(lang)
  resetLegalPages()
}

function clearDemoData(): void {
  clearPractices()
  clearContent()
  patientInformation.faq = []
  Object.assign(firstVisit, { hint: '', form: null })
  for (const slug of Object.keys(legalPages)) delete legalPages[slug]
}
