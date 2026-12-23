import { language } from '../i18n'

const LOCALE = { de: 'de-DE', en: 'en-GB' } as const
const ZONE = 'Europe/Berlin'

/** Locale for Intl formatting in the current language (British English: 24-hour clock, day first). */
export function locale(): string {
  return LOCALE[language.value]
}

export function formatDate(value: Date | string, style: 'long' | 'medium' | 'short' | 'full' = 'long'): string {
  return new Intl.DateTimeFormat(locale(), { dateStyle: style, timeZone: ZONE }).format(new Date(value))
}

export function formatTime(value: Date | string): string {
  return new Intl.DateTimeFormat(locale(), { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: ZONE }).format(
    new Date(value),
  )
}

export function formatDateParts(value: Date | string, options: Intl.DateTimeFormatOptions): string {
  return new Intl.DateTimeFormat(locale(), { timeZone: ZONE, ...options }).format(new Date(value))
}
