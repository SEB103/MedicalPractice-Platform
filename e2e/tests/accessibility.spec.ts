// Automated WCAG 2 A/AA scan (axe-core) of the most used pages. Fails on serious/critical findings.
import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { staffPage } from '../support/admin'
import { login } from '../support/patient'
import { BACKEND } from '../support/urls'
import { BEN, RECEPTION } from '../support/users'

async function seriousFindings(page: Page, include?: string) {
  // Days the booking calendar does not offer are inactive controls, exempt from WCAG 1.4.3.
  let builder = new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa'])
    .exclude('.q-date__calendar-item--out')
  if (include) builder = builder.include(include)
  const result = await builder.analyze()
  return result.violations
    .filter((v) => v.impact === 'serious' || v.impact === 'critical')
    .map((v) => `${v.id}: ${v.help} (${v.nodes.map((n) => n.target.join(' ')).join(', ')})`)
}

for (const [name, path] of [
  ['Startseite', '/'],
  ['Registrierung', '/registrieren'],
  ['Kontakt mit Formular', '/kontakt'],
  ['Patienteninformationen', '/patienteninformationen'],
] as const) {
  test(`Barrierefreiheit: ${name}`, async ({ page }) => {
    await page.goto(path)
    await expect(page.getByRole('main')).toBeVisible()
    expect(await seriousFindings(page)).toEqual([])
  })
}

test('Barrierefreiheit: Terminbuchung', async ({ page }) => {
  await login(page, BEN)
  await page.goto('/patient/calendar')
  await page.getByRole('button', { name: 'Datum auswählen' }).click()
  await expect(page.getByLabel('Nächste freie Tage')).toBeVisible()
  expect(await seriousFindings(page)).toEqual([])
})

test('Barrierefreiheit: Einstellungen im dunklen Design', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await login(page, BEN)
  await page.goto('/patient/settings')
  await expect(page.getByRole('button', { name: 'Konto löschen …' })).toBeVisible()
  await expect(page.locator('body')).toHaveClass(/body--dark/)
  expect(await seriousFindings(page)).toEqual([])
})

test('Barrierefreiheit: Verwaltung im dunklen Design', async ({ browser }) => {
  const reception = await staffPage(browser, RECEPTION)
  await reception.emulateMedia({ colorScheme: 'dark' })
  for (const path of ['/cms/', '/cms/calendar/', '/cms/patients/']) {
    await reception.goto(`${BACKEND}${path}`)
    await expect(reception.getByRole('main')).toBeVisible()
    expect(await seriousFindings(reception, 'main')).toEqual([])
  }
  await reception.context().close()
})

test('Barrierefreiheit: Praxiskalender (nur eigener Inhaltsbereich)', async ({ browser }) => {
  const reception = await staffPage(browser, RECEPTION)
  await reception.goto(`${BACKEND}/cms/calendar/`)
  const free = reception.getByRole('link', { name: /frei/ })
  // Late on a Sunday the current week has no free time left.
  if ((await free.count()) === 0) await reception.getByRole('link', { name: /Nächste Woche/ }).click()
  await expect(free.first()).toBeVisible()
  // Wagtail's own navigation is third-party markup: scan only the calendar content.
  expect(await seriousFindings(reception, 'main')).toEqual([])
  await reception.context().close()
})
