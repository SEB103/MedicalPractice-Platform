import { devices, expect, type Browser, type Page } from '@playwright/test'
import { BACKEND } from './urls'
import { STAFF_PASSWORD } from './users'

/** Staff work in their own desktop browser context, also when the patient uses a phone. */
export async function staffPage(browser: Browser, email: string): Promise<Page> {
  const context = await browser.newContext({
    ...devices['Desktop Chrome'],
    locale: 'de-DE',
    timezoneId: 'Europe/Berlin',
  })
  const page = await context.newPage()
  await page.goto(`${BACKEND}/cms/login/`)
  await page.getByRole('textbox', { name: 'E-Mail' }).fill(email)
  await page.getByLabel('Passw').fill(STAFF_PASSWORD)
  await page.getByRole('button', { name: 'Anmelden' }).click()
  await expect(page.getByRole('heading', { name: /Heute in der Praxis/ })).toBeVisible()
  return page
}
