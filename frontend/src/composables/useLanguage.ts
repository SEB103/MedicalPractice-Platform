import { language, type Language } from '../i18n'
import { loadLanguage, storeLanguage } from '../i18n/loader'

/** Current language and switching (stored in this browser; see the page "Cookies & Speicher"). */
export function useLanguage() {
  async function setLanguage(lang: Language): Promise<void> {
    if (lang === language.value) return
    storeLanguage(lang)
    await loadLanguage(lang)
  }
  return { language, setLanguage }
}
