// Interface language: German by default, English on request, texts from the server, choice kept.
import { expect, test } from '@playwright/test'

test('Website ist deutsch und wechselt auf Englisch', async ({ page }) => {
  const texts = page.waitForResponse((r) => r.url().includes('/api/v1/texts/?lang=de') && r.ok())
  await page.goto('/')
  await texts
  await expect(page.locator('html')).toHaveAttribute('lang', 'de')
  await expect(page.getByRole('link', { name: 'Termin vereinbaren' })).toBeVisible()

  const english = page.waitForResponse((r) => r.url().includes('/api/v1/texts/?lang=en') && r.ok())
  await page.getByRole('group', { name: 'Sprache' }).getByRole('button', { name: 'English' }).click()
  await english
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
  await expect(page.getByRole('link', { name: 'Book an appointment' })).toBeVisible()
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /services, consultation hours/)

  await page.reload()
  await expect(page.getByRole('link', { name: 'Book an appointment' })).toBeVisible()
  expect(await page.evaluate(() => localStorage.getItem('medicalpractice-language'))).toBe('en')

  await page.getByRole('group', { name: 'Language' }).getByRole('button', { name: 'Deutsch' }).click()
  await expect(page.getByRole('link', { name: 'Termin vereinbaren' })).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang', 'de')
})
