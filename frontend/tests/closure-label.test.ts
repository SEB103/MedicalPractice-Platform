import { describe, expect, it } from 'vitest'
import { closureLabel } from '../src/services/schedule'

const asIs = (day: string) => day

describe('closureLabel', () => {
  it('shows a single day once, for example a public holiday', () => {
    const holiday = { start_date: '2027-01-06', end_date: '2027-01-06', reason: 'Heilige Drei Könige' }
    expect(closureLabel(holiday, asIs)).toBe('2027-01-06 · Heilige Drei Könige')
  })
  it('shows a period with and without a text', () => {
    const period = { start_date: '2026-12-24', end_date: '2027-01-02', reason: '' }
    expect(closureLabel(period, asIs)).toBe('2026-12-24 – 2027-01-02')
    expect(closureLabel({ ...period, reason: 'Praxisurlaub' }, asIs)).toBe('2026-12-24 – 2027-01-02 · Praxisurlaub')
  })
})
