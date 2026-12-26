import { describe, expect, it } from 'vitest'
import { berlinDate, berlinTime, roleFor, toAppointment, type MeDto } from '../src/services/api'

const patient = (status: 'pending' | 'approved' | 'rejected' | 'blocked'): MeDto => ({
  email: 'max@example.invalid',
  email_verified: true,
  language: 'de',
  patient: {
    first_name: 'Max',
    last_name: 'Mustermann',
    birth_date: '1980-05-17',
    phone: '',
    street: '',
    postal_code: '',
    city: '',
    status,
    account_linked: false,
    first_visit: false,
  },
})

describe('real API mapping', () => {
  it('maps the server patient status to the prototype role', () => {
    expect(roleFor(null)).toBe('visitor')
    expect(roleFor({ email: 'praxis@example.invalid', email_verified: true, language: 'de', patient: null })).toBe('visitor')
    expect(roleFor(patient('approved'))).toBe('approved')
    expect(roleFor(patient('pending'))).toBe('pending')
    expect(roleFor(patient('rejected'))).toBe('pending')
  })

  it('maps an open move request to local date and time', () => {
    const dto = {
      id: 5,
      service: null,
      start: '2026-11-02T08:00:00Z',
      end: '2026-11-02T08:30:00Z',
      status: 'confirmed',
      decline_reason: '',
      replaces: null,
      can_change: true,
      pending_move: { id: 6, start: '2026-11-03T23:30:00Z' },
    } as unknown as Parameters<typeof toAppointment>[0]
    expect(toAppointment(dto).pendingMove).toEqual({ id: '6', date: '2026-11-04', time: '00:30' })
    expect(toAppointment({ ...dto, pending_move: null, replaces: 4 })).toMatchObject({ replaces: '4' })
    expect(toAppointment({ ...dto, pending_move: null })).not.toHaveProperty('pendingMove')
  })

  it('shows server times in Europe/Berlin across daylight saving time', () => {
    expect(berlinTime('2026-11-02T08:00:00Z')).toBe('09:00')
    expect(berlinTime('2027-06-07T07:00:00Z')).toBe('09:00')
    expect(berlinDate('2026-10-25T23:30:00Z')).toBe('2026-10-26')
  })
})
