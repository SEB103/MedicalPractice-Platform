// Fictional identities of the e2e practice. Staff are created by `manage.py e2e_reset`
// (backend/practice/management/commands/e2e_reset.py); the password is test-only.
export const STAFF_PASSWORD = 'E2E-nur-lokal-2026!'
export const DOCTOR = 'praxis.e2e@example.invalid'
export const RECEPTION = 'empfang.e2e@example.invalid'
export const PATIENT_PASSWORD = 'E2E-Patient-2026!'
/** Seeded approved patients: Jana has one confirmed appointment tomorrow, Ben has none. */
export const JANA = 'jana.e2e@example.invalid'
export const BEN = 'ben.e2e@example.invalid'

/** A fresh fictional address per test run, so mails of earlier runs never match. */
export function uniqueEmail(name: string): string {
  return `${name}.${Date.now().toString(36)}@example.invalid`
}
