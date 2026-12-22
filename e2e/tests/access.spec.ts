// Access checks: no patient data without login, no access to another patient's appointment.
import { expect, test } from '@playwright/test'
import { login } from '../support/patient'
import { BEN, JANA } from '../support/users'

test('Patientenbereich ohne Anmeldung führt zum Login', async ({ page }) => {
  await page.goto('/#/patient/overview')
  await expect(page).toHaveURL(/#\/anmelden/)
  await expect(page.getByRole('heading', { name: 'Willkommen zurück.' })).toBeVisible()
  const response = await page.request.get('/api/v1/appointments/')
  expect([401, 403]).toContain(response.status())
})

test('Fremder Termin ist nicht sichtbar, auch nicht über die API', async ({ page, browser }) => {
  const janaContext = await browser.newContext()
  const jana = await janaContext.newPage()
  await login(jana, JANA)
  const list = (await (await jana.request.get('/api/v1/appointments/')).json()) as { id: number }[]
  expect(list).toHaveLength(1)
  const id = list[0]!.id
  await janaContext.close()

  await login(page, BEN)
  await page.goto(`/#/patient/details/${id}`)
  await expect(page.getByText('Dieser Termin wurde nicht gefunden')).toBeVisible()
  expect((await page.request.get(`/api/v1/appointments/${id}/calendar/`)).status()).toBe(404)
  expect((await page.request.post(`/api/v1/appointments/${id}/cancel/`)).status()).toBeGreaterThanOrEqual(403)
})
