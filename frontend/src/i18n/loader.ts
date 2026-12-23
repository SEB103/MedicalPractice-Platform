import { Lang, type QuasarLanguage } from 'quasar'
import { apiMode } from '../config/api'
import { applyMessages, DEFAULT_LANGUAGE, isLanguage, STORAGE_KEY, type Language, type Messages } from '.'

const QUASAR_LANG: Record<Language, () => Promise<{ default: QuasarLanguage }>> = {
  de: () => import('quasar/lang/de-DE') as Promise<{ default: QuasarLanguage }>,
  en: () => import('quasar/lang/en-US') as Promise<{ default: QuasarLanguage }>,
}

/** The visitor's stored choice; German when none (browser settings are deliberately ignored). */
export function storedLanguage(): Language {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return isLanguage(value) ? value : DEFAULT_LANGUAGE
  } catch {
    return DEFAULT_LANGUAGE
  }
}

export function storeLanguage(lang: Language): void {
  try {
    localStorage.setItem(STORAGE_KEY, lang)
  } catch {
    /* private mode: the choice lasts until the page is closed */
  }
}

async function fetchTexts(lang: Language): Promise<Messages | undefined> {
  if (!apiMode) return undefined
  try {
    const response = await fetch(`/api/v1/texts/?lang=${lang}`, {
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    })
    if (!response.ok) return undefined
    const data = (await response.json()) as { texts?: Messages }
    return data.texts
  } catch {
    return undefined
  }
}

/** Load texts for `lang` (server, else bundled), switch Quasar's own labels and <html lang>. */
export async function loadLanguage(lang: Language): Promise<void> {
  const [texts, quasarLang] = await Promise.all([fetchTexts(lang), QUASAR_LANG[lang]().catch(() => null)])
  applyMessages(lang, texts)
  // Quasar's own type for language packs and Lang.set() disagree on formatNumber; the packs are valid.
  if (quasarLang) Lang.set(quasarLang.default as unknown as Parameters<typeof Lang.set>[0])
  document.documentElement.lang = lang
}
