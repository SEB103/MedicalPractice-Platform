// Addresses without "#": pages open and reload by their address, links from older e-mails still work.
import { expect, test } from '@playwright/test'

test('Seiten öffnen direkt über ihre Adresse und nach dem Neuladen', async ({ page }) => {
  await page.goto('/leistungen')
  await page.getByRole('link', { name: 'Im Detail' }).first().click()
  await expect(page).toHaveURL(/\/leistungen\/\d+$/)
  await expect(page).toHaveTitle(/^Beratung · /)
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Beratung', level: 1 })).toBeVisible()
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', 'Gespräch')
  await expect(page.locator('meta[name="robots"]')).toHaveCount(0)

  await page.goto('/gibt/es/nicht')
  await expect(page.getByText('404')).toBeVisible()
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex')
})

test('Links aus älteren E-Mails führen zur neuen Adresse', async ({ page }) => {
  await page.goto('/#/kontakt')
  await expect(page).toHaveURL(/9100\/kontakt$/)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await page.goto('/#/passwort-neu?uid=MQ&token=alt')
  await expect(page).toHaveURL(/9100\/passwort-neu\?uid=MQ&token=alt$/)
  await page.goto('/#/patient/appointments')
  await expect(page).toHaveURL(/9100\/anmelden\?next=/)
})

test('Suchmaschinen bleiben bis zur Freigabe ausgesperrt', async ({ request }) => {
  expect(await (await request.get('/robots.txt')).text()).toContain('Disallow: /')
  expect((await request.get('/sitemap.xml')).status()).toBe(404)
})
