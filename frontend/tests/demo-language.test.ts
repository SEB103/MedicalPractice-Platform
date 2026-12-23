// @vitest-environment jsdom
// Practice texts per language (stage E5): demo data switches with the language, legal pages stay German.
import { afterEach, expect, it } from 'vitest'
import { applyMessages } from '../src/i18n'
import { applyDemoLanguage } from '../src/mocks/demo-language'
import { contentByTheme } from '../src/mocks/content'
import { firstVisit } from '../src/mocks/first-visit'
import { legalPages } from '../src/mocks/legal'
import { patientInformation } from '../src/mocks/patient-information'
import { allDemoServices, practices, practicesByLanguage } from '../src/mocks/practice'
import { applySharedContent } from '../src/services/cms-content'
import { durationFor, isKnownService } from '../src/services/schedule'
import type { ContentDto } from '../src/services/api'

afterEach(() => {
  applyDemoLanguage('de')
  applyMessages('de')
})

it('switches demo practices, content, FAQ and first-visit hint to English', () => {
  applyDemoLanguage('en')
  expect(practices.hausarzt.services[0]!.title).toBe('General practice consultation')
  expect(practices.hausarzt.headline).toBe('Medicine that takes time. For you.')
  expect(contentByTheme.psychiatry.hero.lead).toBe('A place to arrive.')
  expect(contentByTheme.hausarzt.serviceDetails[0]!.preparation[2]).toMatch(/medical information/)
  expect(patientInformation.faq[0]!.q).toBe('How do I make an appointment?')
  expect(firstVisit.hint).toMatch(/^Please arrive 15 minutes early/)

  applyDemoLanguage('de')
  expect(practices.hausarzt.services[0]!.title).toBe('Hausärztliche Beratung')
  expect(patientInformation.faq[0]!.q).toBe('Wie vereinbare ich einen Termin?')
})

it('keeps ids, durations and icons identical in both languages', () => {
  for (const theme of ['hausarzt', 'psychiatry', 'gemeinschaft'] as const) {
    const shape = (lang: 'de' | 'en') =>
      practicesByLanguage[lang][theme].services.map(({ id, icon, durationMinutes }) => [id, icon, durationMinutes])
    expect(shape('en')).toEqual(shape('de'))
  }
})

it('knows demo appointments booked in the other language', () => {
  applyDemoLanguage('en')
  expect(isKnownService('Hausärztliche Beratung')).toBe(true)
  expect(durationFor('Vorsorge & Prävention')).toBe(45)
  expect(allDemoServices().some((s) => s.title === 'Check-ups & prevention')).toBe(true)
})

it('resets CMS legal pages to the German drafts when the language changes', () => {
  const api = {
    site: { gallery: [] },
    contact: {},
    faq: [],
    services: [],
    legal: {
      impressum: { language: 'en', title: 'Legal notice', intro: '', sections: [{ heading: 'Provider', text: 'x' }] },
    },
  } as unknown as ContentDto
  applySharedContent(api, null)
  expect(legalPages.impressum!.title).toBe('Legal notice')
  expect(legalPages.impressum!.language).toBe('en')

  applyDemoLanguage('de')
  expect(legalPages.impressum!.title).toBe('Impressum')
  expect(legalPages.impressum!.language ?? 'de').toBe('de')
})
