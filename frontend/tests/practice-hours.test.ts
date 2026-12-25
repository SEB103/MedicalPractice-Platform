// Weekday names and "closed" follow the language of the website.
import { afterEach, expect, it } from 'vitest'
import { applyMessages } from '../src/i18n'
import { describeHours } from '../src/services/practice-hours'

afterEach(() => applyMessages('de'))

it('lists Monday to Sunday in the current language', () => {
  const weekly = { 1: [{ start: '08:00', end: '12:00' }], 0: [] }
  expect(describeHours(weekly)[0]).toEqual(['Montag', '08:00–12:00'])
  expect(describeHours(weekly)[6]).toEqual(['Sonntag', 'Geschlossen'])
  applyMessages('en')
  expect(describeHours(weekly)[0]).toEqual(['Monday', '08:00–12:00'])
  expect(describeHours(weekly)[6]).toEqual(['Sunday', 'Closed'])
  expect(describeHours({})).toEqual([])
})
