// @docs: screenshots for docs/images (fictional e2e data only). Not part of the normal run:
// `npm run docs:screenshots` uses playwright.docs.config.ts. The website is shot in German and
// English, the administration in German (its default).
import { expect, test, type Page } from '@playwright/test'
import { staffPage } from '../support/admin'
import { bookNextFreeSlot, login } from '../support/patient'
import { BEN, DOCTOR } from '../support/users'

const IMAGES = '../docs/images'
const STORAGE_KEY = 'medicalpractice-language'

test.use({ viewport: { width: 1280, height: 800 } })

async function useLanguage(page: Page, language: 'de' | 'en') {
  await page.evaluate(([key, value]) => localStorage.setItem(key, value), [STORAGE_KEY, language])
  const texts = page.waitForResponse((r) => r.url().includes(`/api/v1/texts/?lang=${language}`) && r.ok())
  await page.reload()
  await texts
  await expect(page.locator('html')).toHaveAttribute('lang', language)
}

async function shoot(page: Page, file: string) {
  await page.waitForLoadState('networkidle')
  await page.screenshot({ path: `${IMAGES}/${file}` })
}

test('@docs Website: Startseite, Terminbuchung, Übersicht und Hilfe (DE und EN)', async ({ page }) => {
  await login(page, BEN)
  await bookNextFreeSlot(page) // the dashboard then shows an open request

  for (const language of ['de', 'en'] as const) {
    await page.goto('/#/')
    await useLanguage(page, language)
    await shoot(page, `${language}/home.png`)

    await page.goto('/#/termine')
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await shoot(page, `${language}/booking.png`)

    await page.goto('/#/patient/overview')
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.getByText(/^(Loading appointments|Termine werden geladen)/)).toHaveCount(0)
    await expect(page.getByRole('button', { name: /^(What does|Was bedeutet)/ }).first()).toBeVisible()
    await shoot(page, `${language}/dashboard.png`)

    await page.keyboard.press('F1')
    await expect(page.getByTestId('help-panel')).toBeVisible()
    await shoot(page, `${language}/help.png`)
    await page.keyboard.press('Escape')
  }
})

test('@docs Verwaltung: Startseite, Kalender und Hilfe', async ({ browser }) => {
  const page = await staffPage(browser, DOCTOR)
  await page.setViewportSize({ width: 1280, height: 800 })
  await shoot(page, 'admin/admin-home.png')

  await page.getByRole('link', { name: 'Kalender' }).first().click()
  await expect(page.getByRole('heading', { name: 'Kalender' })).toBeVisible()
  await shoot(page, 'admin/admin-calendar.png')

  await page.keyboard.press('F1')
  await expect(page.getByTestId('admin-help-panel').getByRole('heading', { name: 'Kalender' })).toBeFocused()
  await shoot(page, 'admin/admin-help.png')
  await page.context().close()
})
