// @vitest-environment jsdom
// Interface texts: catalog parity, lookup and fallback, language choice, API error texts.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import en from '../../i18n/catalog/en.json'
import de from '../../i18n/catalog/de.json'
import { applyMessages, hasText, language, STORAGE_KEY, t, tn } from '../src/i18n'
import { loadLanguage, storedLanguage } from '../src/i18n/loader'
import { api } from '../src/services/http'

const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()

afterEach(() => {
  applyMessages('de')
  localStorage.clear()
  vi.unstubAllGlobals()
})

describe('catalog', () => {
  it('has the same keys and placeholders in English and German', () => {
    expect(Object.keys(de).sort()).toEqual(Object.keys(en).sort())
    for (const [key, source] of Object.entries(en as Record<string, string>))
      expect(placeholders((de as Record<string, string>)[key]!), key).toEqual(placeholders(source))
  })

  it('contains every literal key the code uses', () => {
    const files: string[] = []
    const walk = (dir: string) => {
      for (const name of readdirSync(dir)) {
        const path = join(dir, name)
        if (statSync(path).isDirectory()) walk(path)
        else if (/\.(vue|ts)$/.test(name)) files.push(path)
      }
    }
    walk(join(__dirname, '../src'))
    const used = new Set<string>()
    for (const file of files)
      for (const m of readFileSync(file, 'utf8').matchAll(/(?<![\w$.])\$?tn?\(\s*'([a-z][\w.]+)'/g)) used.add(m[1]!)
    const missing = [...used].filter((key) => !(key in en) && !(`${key}.one` in en))
    expect(missing).toEqual([])
  })
})

describe('t()', () => {
  it('is German by default and switches to English', () => {
    expect(language.value).toBe('de')
    expect(t('nav.public.contact')).toBe('Kontakt')
    applyMessages('en')
    expect(t('nav.public.contact')).toBe('Contact')
  })

  it('fills placeholders, chooses plural forms and returns unknown keys unchanged', () => {
    expect(t('legal.page.reviewed', { date: '1. Mai 2026' })).toBe('Von der Praxis geprüft am 1. Mai 2026.')
    expect(tn('dashboard.upcoming_count', 1)).toBe('1 bevorstehender Termin oder Anfrage')
    expect(tn('dashboard.upcoming_count', 3)).toBe('3 bevorstehende Termine und Anfragen')
    expect(t('no.such.key')).toBe('no.such.key')
  })

  it('prefers texts edited by the practice and falls back to English for missing ones', () => {
    applyMessages('de', { 'nav.public.contact': 'Kontakt aufnehmen' }, { 'only.english': 'Only English' })
    expect(t('nav.public.contact')).toBe('Kontakt aufnehmen')
    expect(t('only.english')).toBe('Only English')
  })
})

describe('language choice', () => {
  it('defaults to German and ignores unknown stored values', () => {
    expect(storedLanguage()).toBe('de')
    localStorage.setItem(STORAGE_KEY, 'fr')
    expect(storedLanguage()).toBe('de')
    localStorage.setItem(STORAGE_KEY, 'en')
    expect(storedLanguage()).toBe('en')
  })

  it('loads the bundled catalog without a server and sets the page language', async () => {
    await loadLanguage('en')
    expect(t('nav.public.contact')).toBe('Contact')
    expect(document.documentElement.lang).toBe('en')
  })
})

describe('API errors', () => {
  const respond = (status: number, body: unknown) =>
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(body), { status })))

  it('uses the catalog text for known error codes in the current language', async () => {
    applyMessages('en')
    respond(409, { code: 'slot_unavailable', message: 'Der Termin ist nicht mehr verfügbar.' })
    await expect(api('appointments/')).rejects.toMatchObject({
      code: 'slot_unavailable',
      message: 'This appointment is no longer available. Please choose another time.',
    })
  })

  it("keeps the server's message for other codes and has a generic fallback", async () => {
    respond(400, { code: 'unsupported_language', message: 'Bitte Eingaben prüfen.' })
    await expect(api('x/')).rejects.toMatchObject({ message: 'Bitte Eingaben prüfen.' })
    respond(500, {})
    await expect(api('x/')).rejects.toMatchObject({ message: t('errors.generic') })
    expect(hasText('errors.api.slot_unavailable')).toBe(true)
  })

  it('sends the chosen language and reports network failures in it', async () => {
    applyMessages('en')
    const fetch = vi.fn(async () => {
      throw new TypeError('offline')
    })
    vi.stubGlobal('fetch', fetch)
    await expect(api('x/')).rejects.toMatchObject({ code: 'network_error', message: t('errors.network') })
    expect((fetch.mock.calls[0] as unknown as [string, RequestInit])[1].headers).toMatchObject({ 'X-Language': 'en' })
  })
})
