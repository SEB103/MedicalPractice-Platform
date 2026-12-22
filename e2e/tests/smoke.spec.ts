import { expect, test } from '@playwright/test'

test('Startseite lädt mit Impressum und Datenschutz', async ({ page }) => {
  await page.goto('/')
  const legal = page.getByRole('navigation', { name: 'Rechtliche Informationen' })
  await expect(legal.getByRole('link', { name: 'Impressum' })).toBeVisible()
  await expect(legal.getByRole('link', { name: 'Datenschutz' })).toBeVisible()
})
