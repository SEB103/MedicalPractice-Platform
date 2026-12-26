import { expect, type Page } from '@playwright/test'
import { PATIENT_PASSWORD } from './users'

export async function login(page: Page, email: string, password = PATIENT_PASSWORD) {
  if (!page.url().includes('#/anmelden')) await page.goto('/#/anmelden')
  await page.getByLabel('E-Mail-Adresse').fill(email)
  await page.getByLabel('Passwort').fill(password)
  await page.getByRole('button', { name: 'Anmelden' }).click()
  await expect(page).not.toHaveURL(/#\/anmelden/)
}

/**
 * From the details page: asks to move the appointment to the last time of the second free day (the first
 * times are used by bookings). Returns the requested time.
 */
export async function requestMove(page: Page): Promise<string> {
  await page.getByRole('link', { name: 'Termin verschieben' }).click()
  await expect(page.getByText('bleibt bestehen, bis die Praxis die neue Zeit bestätigt')).toBeVisible()
  await page.getByRole('button', { name: 'Datum auswählen' }).click()
  await page.getByLabel('Nächste freie Tage').getByRole('button').nth(1).click()
  const slot = page.getByRole('button', { name: /^\d\d:\d\d–\d\d:\d\d$/ }).last()
  const time = ((await slot.textContent()) ?? '').trim().slice(0, 5)
  await slot.click()
  await page.getByRole('button', { name: 'Anfrage prüfen' }).click()
  await page.getByRole('button', { name: 'Neue Zeit anfragen' }).click()
  await expect(page.getByText('Termin angefragt')).toBeVisible()
  await expect(page.getByText(/Ihr bestätigter Termin am .* bleibt bestehen/)).toBeVisible()
  return time
}

/**
 * Requests the first time of the second free day the booking calendar offers (no hard-coded day: DST-
 * and weekday-safe). Not the first day: "tomorrow" stops being bookable when a run passes midnight.
 */
export async function bookNextFreeSlot(page: Page) {
  await page.goto('/#/patient/calendar')
  await page.getByRole('button', { name: 'Datum auswählen' }).click()
  await page.getByLabel('Nächste freie Tage').getByRole('button').nth(1).click()
  await page.getByRole('button', { name: /^\d\d:\d\d–\d\d:\d\d$/ }).first().click()
  await page.getByRole('button', { name: 'Anfrage prüfen' }).click()
  await page.getByRole('button', { name: 'Termin anfragen' }).click()
  await expect(page).toHaveURL(/#\/patient\/details\/\d+/)
}
