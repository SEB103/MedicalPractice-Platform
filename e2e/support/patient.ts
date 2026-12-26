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
