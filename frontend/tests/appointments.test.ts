import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import {
  addDays,
  berlinToday,
  canAddToCalendar,
  canChange,
  cancelBooking,
  createBooking,
  keptOriginal,
  isBookableDate,
  nextWorkday,
  seedAppointments,
  slotsFor,
} from '../src/services/appointments'
import { initialState, parseState, STORAGE_KEY } from '../src/services/persistence'
import { protectedRedirect } from '../src/router/guard'
import { useDemoStore } from '../src/stores/demo'
import { usePatientService } from '../src/services/patient-service'
const today = '2026-10-11'
const booking = { date: '2026-10-12', time: '09:00', service: 'Hausärztliche Beratung' }
describe('Booking rules', () => {
  it('calculates the date in Berlin across midnight and DST', () => {
    expect(berlinToday(new Date('2026-10-10T23:15:00Z'))).toBe('2026-10-11')
    expect(berlinToday(new Date('2026-10-25T23:15:00Z'))).toBe('2026-10-26')
  })
  it('finds next working day after Friday', () =>
    expect(nextWorkday('2026-10-09')).toBe('2026-10-12'))
  it('rejects today, past, weekends and outside booking horizon', () => {
    for (const date of [today, '2026-10-10', '2026-10-17', addDays(today, 91)])
      expect(isBookableDate(date, today)).toBe(false)
    expect(isBookableDate(booking.date, today)).toBe(true)
  })
  it('does not offer Friday afternoons', () =>
    expect(slotsFor('2026-10-16', [], today).every((time) => time < '12:00')).toBe(true))
  it('creates a pending request without mutating original records', () => {
    const original = seedAppointments(today)
    const next = createBooking(original, booking, 'new', undefined, today)
    expect(next).toHaveLength(4)
    expect(next.at(-1)?.status).toBe('pending')
    expect(original).toHaveLength(3)
  })
  it('rejects duplicate slots and restores cancelled slots', () => {
    const next = createBooking([], booking, 'new', undefined, today)
    expect(() => createBooking(next, booking, 'duplicate', undefined, today)).toThrow(
      'nicht mehr verfügbar',
    )
    expect(slotsFor(booking.date, cancelBooking(next, 'new', today), today)).toContain(booking.time)
  })
  it('keeps original appointment when rescheduling conflicts', () => {
    const records = createBooking(seedAppointments(today), booking, 'occupied', undefined, today)
    expect(() => createBooking(records, booking, 'replacement', 'demo-1', today)).toThrow()
    expect(records.find((a) => a.id === 'demo-1')?.status).toBe('confirmed')
  })
  it('keeps a confirmed appointment until the practice decides about the move', () => {
    const next = createBooking(seedAppointments(today), booking, 'move', 'demo-1', today)
    const old = next.find((a) => a.id === 'demo-1')!
    const move = next.find((a) => a.id === 'move')!
    expect(old.status).toBe('confirmed')
    expect(old.pendingMove).toEqual({ id: 'move', date: booking.date, time: booking.time })
    expect(move).toMatchObject({ status: 'pending', replaces: 'demo-1' })
    expect(keptOriginal(move, next)?.id).toBe('demo-1')
    expect(slotsFor(old.date, next, today)).not.toContain(old.time)

    const withdrawn = cancelBooking(next, 'move', today)
    expect(withdrawn.find((a) => a.id === 'demo-1')).toEqual(seedAppointments(today)[0])
    const cancelled = cancelBooking(next, 'demo-1', today)
    expect(cancelled.filter((a) => ['demo-1', 'move'].includes(a.id)).map((a) => a.status)).toEqual([
      'cancelled',
      'cancelled',
    ])
  })
  it('replaces an open move request by a new one, started from either appointment', () => {
    const moved = createBooking(seedAppointments(today), booking, 'move', 'demo-1', today)
    const [, ...times] = slotsFor(booking.date, moved, today)
    for (const source of ['demo-1', 'move']) {
      const next = createBooking(moved, { ...booking, time: times.at(-1)! }, 'latest', source, today)
      expect(next.find((a) => a.id === 'move')?.status).toBe('cancelled')
      expect(next.find((a) => a.id === 'demo-1')).toMatchObject({ status: 'confirmed', pendingMove: { id: 'latest' } })
      expect(next.find((a) => a.id === 'latest')?.replaces).toBe('demo-1')
    }
  })
  it('cancels an unconfirmed request at once when it is moved', () => {
    const next = createBooking(seedAppointments(today), booking, 'replacement', 'demo-2', today)
    expect(next.find((a) => a.id === 'demo-2')?.status).toBe('cancelled')
    expect(next.find((a) => a.id === 'replacement')?.status).toBe('pending')
  })
  it('does not modify missing, completed or cancelled records', () => {
    const records = seedAppointments(today)
    expect(() => cancelBooking(records, 'demo-3', today)).toThrow()
    expect(() => createBooking(records, booking, 'new', 'missing', today)).toThrow()
    expect(canChange(records[2]!, today)).toBe(false)
  })
})
describe('Persistence and navigation', () => {
  it('restores valid theme, role and records', () => {
    const state = initialState()
    state.role = 'approved'
    state.theme = 'psychiatry'
    state.mode = 'dark'
    expect(parseState(JSON.stringify(state))).toEqual(state)
  })
  it.each(['null', 'broken', '{}', '{"version":2}', '{"version":1,"appointments":[null]}'])(
    'recovers from damaged storage: %s',
    (raw) => expect(parseState(raw).role).toBe('visitor'),
  )
  it('guards visitor and pending patient routes while allowing public pages', () => {
    expect(protectedRedirect('/patient/overview', 'visitor')).toBe('/anmelden')
    expect(protectedRedirect('/patient/calendar', 'pending')).toBe('/freigabe')
    expect(protectedRedirect('/patient/calendar', 'approved')).toBeUndefined()
    expect(protectedRedirect('/kontakt', 'visitor')).toBeUndefined()
  })
})
describe('Async patient service', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-10-11T12:00:00Z'))
    setActivePinia(createPinia())
    const memory = new Map<string, string>()
    vi.stubGlobal('localStorage', {
      getItem: (key: string) => memory.get(key) || null,
      setItem: (key: string, value: string) => memory.set(key, value),
    })
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })
  async function flush<T>(promise: Promise<T>): Promise<T> {
    const result = promise.then(
      (value) => ({ value }),
      (error) => ({ error }),
    )
    await vi.runAllTimersAsync()
    const outcome = await result
    if ('error' in outcome) throw outcome.error
    return outcome.value
  }
  it('blocks writes for visitors and pending users', async () => {
    const demo = useDemoStore()
    const api = usePatientService()
    await expect(flush(api.book(booking))).rejects.toThrow('freigegebener')
    demo.state.role = 'pending'
    await expect(flush(api.cancel('demo-1'))).rejects.toThrow('freigegebener')
  })
  it('rechecks role after asynchronous delay (logout during request)', async () => {
    const demo = useDemoStore()
    demo.state.role = 'approved'
    const pending = usePatientService().book(booking)
    demo.state.role = 'visitor'
    await expect(flush(pending)).rejects.toThrow('freigegebener')
    expect(demo.state.appointments).toHaveLength(3)
  })
  it('runs approved booking, listing, cancellation and reload', async () => {
    const demo = useDemoStore()
    demo.state.role = 'approved'
    const api = usePatientService()
    const record = await flush(api.book(booking))
    expect((await flush(api.list())).some((a) => a.id === record.id)).toBe(true)
    await flush(api.cancel(record.id))
    expect(demo.state.appointments.find((a) => a.id === record.id)?.status).toBe('cancelled')
    expect(parseState(localStorage.getItem(STORAGE_KEY)).appointments).toEqual(
      demo.state.appointments,
    )
  })
  it('survives injected failure without partial mutation and permits retry', async () => {
    const demo = useDemoStore()
    demo.state.role = 'approved'
    demo.failNext = true
    const api = usePatientService()
    await expect(flush(api.book(booking))).rejects.toThrow('Verbindungsfehler')
    expect(demo.state.appointments).toHaveLength(3)
    await flush(api.book(booking))
    expect(demo.state.appointments).toHaveLength(4)
  })
  it('serializes concurrent duplicate bookings through validation', async () => {
    useDemoStore().state.role = 'approved'
    const api = usePatientService()
    const results = Promise.allSettled([api.book(booking), api.book(booking)])
    await vi.runAllTimersAsync()
    expect((await results).map((result) => result.status).sort()).toEqual(['fulfilled', 'rejected'])
  })
  it('reset restores visitor and seeded data', () => {
    const demo = useDemoStore()
    demo.state.role = 'approved'
    demo.state.appointments = []
    demo.reset()
    expect(demo.state.role).toBe('visitor')
    expect(demo.state.appointments).toHaveLength(3)
  })
})

describe('calendar file download', () => {
  const base = { id: '1', time: '09:00', service: 'Termin', durationMinutes: 30 }
  it('is offered only for confirmed appointments from today on', () => {
    const today = '2027-03-29'
    expect(canAddToCalendar({ ...base, date: today, status: 'confirmed' }, today)).toBe(true)
    expect(canAddToCalendar({ ...base, date: '2027-04-02', status: 'confirmed' }, today)).toBe(true)
    expect(canAddToCalendar({ ...base, date: '2027-03-28', status: 'confirmed' }, today)).toBe(false)
    expect(canAddToCalendar({ ...base, date: '2027-04-02', status: 'pending' }, today)).toBe(false)
    expect(canAddToCalendar({ ...base, date: '2027-04-02', status: 'cancelled' }, today)).toBe(false)
  })
})
