// Patient journey: register → confirm e-mail → approval by reception → book → confirmation by
// the practice → calendar file → cancel. Fictional data only; runs on desktop and phone size.
import { expect, test } from '@playwright/test'
import { staffPage } from '../support/admin'
import { deleteMail, mailLink } from '../support/mailpit'
import { bookNextFreeSlot, login } from '../support/patient'
import { BACKEND } from '../support/urls'
import { PATIENT_PASSWORD, RECEPTION, uniqueEmail } from '../support/users'

test('Patient registriert sich, wird freigegeben, bucht, erhält Bestätigung und sagt ab', async ({
  page,
  browser,
}) => {
  const email = uniqueEmail('tom')
  const lastName = `Testmann-${email.split('.')[1]!.split('@')[0]}`

  await test.step('Registrieren', async () => {
    await page.goto('/#/registrieren')
    await page.getByLabel('Vorname').fill('Tom')
    await page.getByLabel('Nachname').fill(lastName)
    await page.getByLabel('Geburtsdatum').fill('1980-05-06')
    await page.getByLabel('E-Mail-Adresse').fill(email)
    await page.getByLabel('Passwort').fill(PATIENT_PASSWORD)
    await page.getByRole('checkbox', { name: /Datenschutzhinweise zur Kenntnis genommen/ }).click()
    await page.getByRole('button', { name: 'Registrieren' }).click()
    await expect(page.getByText('Vielen Dank für Ihre Registrierung')).toBeVisible()
    await login(page, email)
    await expect(page.getByRole('heading', { name: 'Ihre Freigabe steht noch aus.' })).toBeVisible()
    await expect(page.getByText('Bitte bestätigen Sie Ihre E-Mail-Adresse')).toBeVisible()
  })

  await test.step('E-Mail-Adresse bestätigen', async () => {
    const link = await mailLink(email, 'E-Mail-Adresse', /http:\/\/localhost:9100\/#\/email-bestaetigen\?\S+/)
    await page.goto(link)
    await expect(page.getByText('Ihre E-Mail-Adresse ist bestätigt')).toBeVisible()
  })

  const reception = await staffPage(browser, RECEPTION)
  await test.step('Empfang gibt die Registrierung frei', async () => {
    await reception.goto(`${BACKEND}/cms/patients/?q=${lastName}`)
    await reception.getByRole('link', { name: lastName }).click()
    await reception.getByRole('button', { name: 'Als neuen Patienten freigeben' }).click()
    await expect(reception.getByText('Patient freigegeben.')).toBeVisible()
  })

  await test.step('Patient fragt den nächsten freien Termin an', async () => {
    await page.reload()
    await bookNextFreeSlot(page)
    await expect(page.getByText('Termin angefragt')).toBeVisible()
  })

  await test.step('Empfang bestätigt die Anfrage', async () => {
    await reception.goto(`${BACKEND}/cms/`)
    await reception.getByRole('link', { name: /Terminanfragen\s*\(?\d/ }).click()
    await reception.getByRole('row', { name: new RegExp(lastName) }).getByRole('link').first().click()
    await reception.getByRole('button', { name: 'Bestätigen' }).click()
    await expect(reception.getByText(/bestätigt/i).first()).toBeVisible()
    await reception.context().close()
  })

  await test.step('Patient sieht die Bestätigung und lädt die Kalenderdatei', async () => {
    await page.reload()
    await expect(page.getByText('Termin bestätigt')).toBeVisible()
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('link', { name: 'In Kalender eintragen' }).click(),
    ])
    expect(download.suggestedFilename()).toBe('termin.ics')
    const stream = await download.createReadStream()
    let ics = ''
    for await (const chunk of stream) ics += chunk
    expect(ics).toContain('BEGIN:VEVENT')
  })

  await test.step('Patient sagt den Termin ab', async () => {
    await page.getByRole('button', { name: 'Termin absagen' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Termin absagen' }).click()
    await expect(page.getByText('Termin abgesagt', { exact: true }).first()).toBeVisible()
    await expect(page.getByRole('button', { name: 'Termin absagen' })).toHaveCount(0)
  })

  await deleteMail(email)
})
