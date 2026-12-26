import { serviceById } from './service-catalog'
import {
  scheduleFor,
  windowsFor,
  minutes,
  timeLabel,
  durationFor,
  isKnownService,
  type ScheduleConfig,
} from './schedule'
import type { Appointment, Booking } from '../types/domain'
import { t } from '../i18n'
import { formatDate as formatLongDate } from '../utils/format'
export function berlinToday(now = new Date()): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Europe/Berlin',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(now)
  return ['year', 'month', 'day']
    .map((key) => parts.find((part) => part.type === key)?.value)
    .join('-')
}
export function addDays(day: string, amount: number): string {
  const value = new Date(day + 'T12:00:00Z')
  value.setUTCDate(value.getUTCDate() + amount)
  return value.toISOString().slice(0, 10)
}
export function isWorkday(day: string): boolean {
  const value = new Date(day + 'T12:00:00Z').getUTCDay()
  return value > 0 && value < 6
}
export function nextWorkday(day: string): string {
  let value = addDays(day, 1)
  while (!isWorkday(value)) value = addDays(value, 1)
  return value
}
export function isBookableDate(
  day: string,
  today = berlinToday(),
  config = scheduleFor(today),
): boolean {
  return (
    /^\d{4}-\d{2}-\d{2}$/.test(day) &&
    day > today &&
    day <= addDays(today, config.horizonDays) &&
    !isNaN(Date.parse(day)) &&
    new Date(day + 'T12:00:00Z').toISOString().startsWith(day) &&
    windowsFor(day, config).length > 0
  )
}
export function canChange(item: Appointment, today = berlinToday()): boolean {
  return ['confirmed', 'pending'].includes(item.status) && item.date > today
}
/** Confirmed appointments from today on can be downloaded as a calendar file (.ics). */
export function canAddToCalendar(item: Appointment, today = berlinToday()): boolean {
  return item.status === 'confirmed' && item.date >= today
}
export function slotsFor(
  day: string,
  records: Appointment[],
  today = berlinToday(),
  durationMinutes = 30,
  config: ScheduleConfig = scheduleFor(today),
  ignoreId?: string,
): string[] {
  if (
    !isBookableDate(day, today, config) ||
    !Number.isFinite(durationMinutes) ||
    durationMinutes <= 0
  )
    return []
  const busy = records.filter(
    (a) => a.date === day && a.id !== ignoreId && ['pending', 'confirmed'].includes(a.status),
  )
  const slots: string[] = []
  for (const window of windowsFor(day, config)) {
    for (
      let start = minutes(window.start);
      start + durationMinutes <= minutes(window.end);
      start += config.stepMinutes
    ) {
      if (
        !busy.some(
          (a) =>
            start < minutes(a.time) + (a.durationMinutes ?? 30) + config.bufferMinutes &&
            start + durationMinutes + config.bufferMinutes > minutes(a.time),
        )
      )
        slots.push(timeLabel(start))
    }
  }
  return slots
}
export function firstAvailableDate(
  records: Appointment[],
  duration = 30,
  today = berlinToday(),
  ignoreId?: string,
): string | null {
  const config = scheduleFor(today)
  for (let offset = 1; offset <= config.horizonDays; offset++) {
    const day = addDays(today, offset)
    if (slotsFor(day, records, today, duration, config, ignoreId).length) return day
  }
  return null
}
/** For an open request to move: the confirmed appointment that stays valid until the decision. */
export function keptOriginal(item: Appointment, records: Appointment[]): Appointment | undefined {
  if (item.status !== 'pending') return undefined
  return records.find((record) => record.pendingMove?.id === item.id)
}
export function createBooking(
  records: Appointment[],
  input: Booking,
  id: string,
  replaceId?: string,
  today = berlinToday(),
): Appointment[] {
  const original = replaceId ? records.find((item) => item.id === replaceId) : undefined
  if (replaceId && (!original || !canChange(original, today)))
    throw new Error('Dieser Termin kann nicht mehr verschoben werden.')
  const selected =
    input.practiceProfile && input.serviceId
      ? serviceById(input.practiceProfile, input.serviceId)
      : undefined
  // As on the server: a confirmed appointment stays; only an own open request is replaced at once.
  const kept = original?.status === 'confirmed' ? original : original && keptOriginal(original, records)
  const superseded = original?.status === 'confirmed' ? original.pendingMove?.id : original?.id
  const duration =
    selected?.durationMinutes ??
    (original?.service === input.service ? original.durationMinutes : undefined) ??
    durationFor(input.service)
  if (
    (input.serviceId && (!selected || selected.title !== input.service)) ||
    !isKnownService(input.service) ||
    (original?.date === input.date && original.time === input.time) ||
    !slotsFor(input.date, records, today, duration, scheduleFor(today), superseded).includes(
      input.time,
    )
  )
    throw new Error(t('errors.slot_unavailable'))
  const next = records.map((item) => {
    if (item.id === superseded) return { ...item, status: 'cancelled' as const }
    if (item.id === kept?.id) return { ...item, pendingMove: { id, date: input.date, time: input.time } }
    return item
  })
  const replaces = kept?.id ?? original?.id
  return [
    ...next,
    { ...input, durationMinutes: duration, id, status: 'pending', ...(replaces ? { replaces } : {}) },
  ]
}
export function cancelBooking(
  records: Appointment[],
  id: string,
  today = berlinToday(),
): Appointment[] {
  const item = records.find((record) => record.id === id)
  if (!item || !canChange(item, today))
    throw new Error(t('errors.cannot_cancel'))
  return records.map((record) => {
    const { pendingMove, ...rest } = record
    if (record.id === id || record.id === item.pendingMove?.id) return { ...rest, status: 'cancelled' }
    return pendingMove?.id === id ? rest : record
  })
}
export function seedAppointments(today = berlinToday()): Appointment[] {
  const seedDay = (offset: number) => {
    for (let i = offset; i <= 90; i++) {
      const d = addDays(today, i)
      if (slotsFor(d, [], today).length) return d
    }
    return nextWorkday(addDays(today, offset))
  }
  return [
    {
      id: 'demo-1',
      date: seedDay(3),
      time: '09:00',
      service: 'Erstgespräch',
      durationMinutes: 30,
      status: 'confirmed',
    },
    {
      id: 'demo-2',
      date: seedDay(12),
      time: '09:00',
      service: 'Verlaufsgespräch',
      durationMinutes: 30,
      status: 'pending',
    },
    {
      id: 'demo-3',
      date: addDays(today, -9),
      time: '11:00',
      service: 'Ärztliche Beratung',
      durationMinutes: 30,
      status: 'completed',
    },
  ]
}
/** A calendar day (YYYY-MM-DD) as a long date in the current language. */
export function formatDate(day: string): string {
  return formatLongDate(new Date(day + 'T12:00:00Z'), 'long')
}

export function isUpcoming(item: Appointment, now = new Date()): boolean {
  if (!['confirmed', 'pending'].includes(item.status)) return false
  const today = berlinToday(now)
  const time = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Berlin',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).format(now)
  return item.date > today || (item.date === today && item.time >= time)
}
