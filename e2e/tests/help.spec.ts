// In-app help (stage F1): F1 opens the topic of the current page, statuses explain themselves.
import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { bookNextFreeSlot, login } from '../support/patient'
import { BEN } from '../support/users'

test('Hilfe: F1 öffnet das Thema der Seite, Status erklärt sich', async ({ page }) => {
  await login(page, BEN)
  await page.goto('/#/patient/overview')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()

  await page.keyboard.press('F1')
  const panel = page.getByTestId('help-panel')
  await expect(panel.getByRole('heading', { name: 'Ihre Übersicht' })).toBeFocused()
  const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).include('.help-panel').analyze()
  expect(axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')).toEqual([])

  // Related topics open inside the panel; Esc closes it and gives the focus back.
  await panel.getByRole('button', { name: 'Meine Termine' }).click()
  await expect(panel.getByRole('heading', { name: 'Meine Termine' })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(panel).toHaveCount(0)

  // The "?" button in the header opens it, too.
  await page.getByTestId('help-open').click()
  await expect(panel).toBeVisible()
  await page.keyboard.press('Escape')

  await bookNextFreeSlot(page)
  await page.getByRole('button', { name: /Was bedeutet „Termin angefragt“/ }).click()
  await expect(page.getByTestId('status-explanation')).toContainText('noch nicht bestätigt')
  await page.keyboard.press('Escape')

  // Clean up: cancel the request again.
  await page.getByRole('button', { name: 'Termin absagen' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Termin absagen' }).click()
  await expect(page.getByText('Termin abgesagt.')).toBeVisible()
})
