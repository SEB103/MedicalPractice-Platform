import { apiMode } from '../config/api'
import { language, type Language } from '../i18n'
import { loadLanguage, storeLanguage } from '../i18n/loader'
import { authApi } from '../services/api'
import { useDemoStore } from '../stores/demo'

/** Current language and switching (stored in this browser; see the page "Cookies & Speicher").
 *
 * A signed-in account also gets the new language for its e-mails and calendar files.
 */
export function useLanguage() {
  const demo = useDemoStore()

  async function setLanguage(lang: Language): Promise<void> {
    if (lang === language.value) return
    storeLanguage(lang)
    await loadLanguage(lang)
    if (apiMode && demo.me && demo.me.language !== lang) {
      try {
        demo.me = await authApi.updateContact({ language: lang })
      } catch {
        /* The site language already changed; e-mails follow at the next sign-in. */
      }
    }
  }
  return { language, setLanguage }
}
