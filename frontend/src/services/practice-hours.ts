import { t } from '../i18n'
import { formatDateParts } from '../utils/format'

export interface WorkingWindow {
  start: string
  end: string
}
export const weeklyHours: Record<number, WorkingWindow[]> = {
  1: [
    { start: '09:00', end: '12:00' },
    { start: '14:00', end: '17:00' },
  ],
  2: [
    { start: '09:00', end: '12:00' },
    { start: '14:00', end: '17:00' },
  ],
  3: [
    { start: '09:00', end: '11:00' },
    { start: '14:00', end: '16:00' },
  ],
  4: [
    { start: '09:00', end: '12:00' },
    { start: '14:00', end: '17:00' },
  ],
  5: [{ start: '09:00', end: '12:00' }],
}
/** Monday to Sunday with their hours in the current language; empty as long as no hours are known. */
export function describeHours(weekly: Record<number, WorkingWindow[]>): [string, string][] {
  if (!Object.keys(weekly).length) return []
  return [1, 2, 3, 4, 5, 6, 0].map((day) => [
    // 7 January 2024 was a Sunday.
    formatDateParts(new Date(Date.UTC(2024, 0, 7 + day, 12)), { weekday: 'long' }),
    (weekly[day] ?? []).map((w) => `${w.start}–${w.end}`).join(' · ') || t('contact.closed'),
  ])
}
