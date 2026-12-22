import { devices, expect, type Browser, type Page } from '@playwright/test'
import { BACKEND } from './urls'
import { STAFF_PASSWORD, STAFF_TOTP_KEY_HEX } from './users'
import { totp } from './totp'

const staffContext = {
  ...devices['Desktop Chrome'],
  locale: 'de-DE',
  timezoneId: 'Europe/Berlin',
}

/** Saved admin session of a staff member, written once per run by tests/auth.setup.ts. */
export function authFile(email: string): string {
  return `.auth/${email}.json`
}

/** Password and authenticator code, as on the real admin login. */
export async function loginWithTwoFactor(page: Page, email: string): Promise<void> {
  await page.goto(`${BACKEND}/cms/login/`)
  await page.getByRole('textbox', { name: 'E-Mail' }).fill(email)
  await page.getByLabel('Passw').fill(STAFF_PASSWORD)
  await page.getByRole('button', { name: 'Anmelden' }).click()
  await page.waitForURL(/\/cms\/2fa\/verify\//)
  await expect(page.getByRole('heading', { name: 'Anmeldung bestätigen' })).toBeVisible()
  await page.getByLabel('Code aus der Authenticator-App').fill(totp(STAFF_TOTP_KEY_HEX))
  await page.getByRole('button', { name: 'Bestätigen' }).click()
  await expect(page.getByRole('heading', { name: /Heute in der Praxis/ })).toBeVisible()
}

/** Staff work in their own desktop browser context, also when the patient uses a phone. */
export async function staffPage(browser: Browser, email: string): Promise<Page> {
  const context = await browser.newContext({ ...staffContext, storageState: authFile(email) })
  const page = await context.newPage()
  await page.goto(`${BACKEND}/cms/`)
  await expect(page.getByRole('heading', { name: /Heute in der Praxis/ })).toBeVisible()
  return page
}

export { staffContext }
