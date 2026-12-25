/**
 * Interface texts (ADR 0006). No interface text lives in code: components call t('<area>.<page>.<element>').
 * Texts come from the API (/api/v1/texts/, editable by the practice) and fall back to the catalog
 * bundled at build time (i18n/catalog/*.json) when the API is unreachable or in the static demo.
 * Lookup: chosen language -> English (source) -> the key itself.
 *
 * The catalog holds neutral texts for a real practice. Only the static demo replaces a text `<key>` by
 * `demo.<key>` where that exists. {practice} and {doctor} are filled in every text (brand.*).
 */
import { ref, shallowRef } from 'vue'
import bundledDe from '../../../i18n/catalog/de.json'
import bundledEn from '../../../i18n/catalog/en.json'
import { apiMode } from '../config/api'

export type Language = 'de' | 'en'
export type Messages = Record<string, string>

export const LANGUAGES: readonly Language[] = ['de', 'en']
export const DEFAULT_LANGUAGE: Language = 'de'
export const STORAGE_KEY = 'medicalpractice-language'

const bundled: Record<Language, Messages> = { de: bundledDe as Messages, en: bundledEn as Messages }

export const language = ref<Language>(DEFAULT_LANGUAGE)
const messages = shallowRef<Messages>({})

const BRAND: Record<string, string> = { practice: 'brand.name', doctor: 'brand.doctor_name' }
const PLACEHOLDER = /\{([a-zA-Z_][a-zA-Z0-9_]*)\}/g

export function isLanguage(value: unknown): value is Language {
  return typeof value === 'string' && (LANGUAGES as readonly string[]).includes(value)
}

/** Text for `key` in the current language; `{name}` placeholders are filled from `params`. */
export function t(key: string, params?: Record<string, string | number>): string {
  const value = messages.value[key]
  if (value === undefined) {
    if (import.meta.env.DEV) console.warn(`[i18n] missing text: ${key}`)
    return key
  }
  return value.replace(PLACEHOLDER, (match, name: string) =>
    params && name in params ? String(params[name]) : (messages.value[BRAND[name] ?? ''] ?? match),
  )
}

/** False for a text the practice still has to write ("[… ergänzen]"): a real website hides its block. */
export function isFilled(key: string): boolean {
  return !apiMode || !t(key).startsWith('[')
}

/** Like t(), choosing `<key>.one` or `<key>.other` by `count` (also passed as `{count}`). */
export function tn(key: string, count: number, params: Record<string, string | number> = {}): string {
  const form = new Intl.PluralRules(language.value).select(count) === 'one' ? 'one' : 'other'
  return t(`${key}.${form}`, { count, ...params })
}

/** Whether a text exists (used to map API error codes to texts). */
export function hasText(key: string): boolean {
  return key in messages.value
}

/** Merge server texts over the bundled catalog: English first, then the chosen language. */
export function applyMessages(lang: Language, server?: Messages, serverEnglish?: Messages): void {
  const merged: Messages = {
    ...bundled.en,
    ...(serverEnglish ?? {}),
    ...(lang === 'en' ? {} : bundled[lang]),
    ...(server ?? {}),
  }
  messages.value = apiMode ? merged : { ...merged, ...demoTexts(merged) }
  language.value = lang
}

/** `demo.<key>` texts under the key they replace in the static demo. */
function demoTexts(all: Messages): Messages {
  return Object.fromEntries(
    Object.entries(all)
      .filter(([key]) => key.startsWith('demo.') && key.slice(5) in all)
      .map(([key, value]) => [key.slice(5), value]),
  )
}

applyMessages(DEFAULT_LANGUAGE)

export function bundledMessages(lang: Language): Messages {
  return bundled[lang]
}
