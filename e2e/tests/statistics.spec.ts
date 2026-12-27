// Statistics report: Praxisleitung opens it from the menu and saves the CSV file. Fictional data only.
import { readFile } from 'node:fs/promises'
import { expect, test } from '@playwright/test'
import { staffPage } from '../support/admin'
import { DOCTOR } from '../support/users'

test('Praxisleitung sieht die Statistik und lädt die CSV-Datei', async ({ browser }) => {
  const lead = await staffPage(browser, DOCTOR)
  await lead.getByRole('button', { name: 'Berichte' }).click()
  await lead.getByRole('link', { name: 'Statistik' }).click()
  await expect(lead.getByRole('heading', { name: 'Statistik', level: 1 })).toBeVisible()
  await expect(lead.getByLabel('Von')).toBeVisible()

  const [file] = await Promise.all([
    lead.waitForEvent('download'),
    lead.getByRole('button', { name: 'Für Excel herunterladen (CSV)' }).click(),
  ])
  expect(file.suggestedFilename()).toMatch(/^statistik-\d{4}-\d{2}-\d{4}-\d{2}\.csv$/)
  expect(await readFile(await file.path(), 'utf-8')).toContain('Monat;Terminart;Stattgefunden')
  await lead.context().close()
})
