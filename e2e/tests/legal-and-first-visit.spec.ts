// Legal links on every kind of page, no appointment data kept in the browser, blank
// questionnaire for the first visit (download only, nothing is uploaded by patients).
import { expect, test, type Page } from '@playwright/test'
import { login } from '../support/patient'
import { JANA } from '../support/users'

async function expectLegalLinks(page: Page) {
  const legal = page.getByRole('navigation', { name: 'Rechtliche Informationen' }).last()
  for (const name of ['Impressum', 'Datenschutz', 'Barrierefreiheit', 'Rechtliches'])
    await expect(legal.getByRole('link', { name, exact: true })).toBeVisible()
}

test('Rechtliche Links auf Website, Registrierung und im Patientenportal', async ({ page }) => {
  for (const path of ['/#/', '/#/registrieren', '/#/rechtliches']) {
    await page.goto(path)
    await expectLegalLinks(page)
  }
  await page.goto('/#/rechtliches')
  await expect(page.getByRole('link', { name: /Cookies/ }).first()).toBeVisible()
  await expect(page.getByRole('link', { name: /Lizenzen/ }).first()).toBeVisible()
  await login(page, JANA)
  await page.goto('/#/patient/appointments')
  await expectLegalLinks(page)
})

test('Termine werden nicht im Browser gespeichert', async ({ page }) => {
  await login(page, JANA)
  await page.goto('/#/patient/appointments')
  await expect(page.getByText('Termin bestätigt').first()).toBeVisible()
  const stored = await page.evaluate(() => localStorage.getItem('medicalpractice-quasar-v1'))
  const appointments = stored ? ((JSON.parse(stored) as { appointments?: unknown[] }).appointments ?? []) : []
  expect(appointments).toHaveLength(0)
})

test('Anamnesebogen: Hinweis beim ersten Besuch und PDF zum Herunterladen', async ({ page }) => {
  await page.goto('/#/patienteninformationen')
  const download = page.getByRole('link', { name: /herunterladen/ })
  await expect(page.getByRole('button', { name: /drucken/ })).toBeVisible()
  const href = await download.getAttribute('href')
  const response = await page.request.get(href!)
  expect(response.status()).toBe(200)
  expect(response.headers()['content-type']).toContain('application/pdf')
  expect((await response.body()).subarray(0, 5).toString()).toBe('%PDF-')

  await login(page, JANA)
  await page.goto('/#/patient/overview')
  await expect(page.getByRole('link', { name: /herunterladen/ })).toBeVisible()
})
