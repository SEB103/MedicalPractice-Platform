// Patient journey: register → confirm e-mail → approval by reception → book → confirmation by
// the practice → calendar file → move (declined, then confirmed) → cancel → waiting list → new e-mail
// address. Fictional data only; runs on desktop and phone size.
import { expect, test } from '@playwright/test'
import { staffPage } from '../support/admin'
import { deleteMail, mailLink, mailText } from '../support/mailpit'
import { bookNextFreeSlot, login, requestMove } from '../support/patient'
import { BACKEND } from '../support/urls'
import { PATIENT_PASSWORD, RECEPTION, uniqueEmail } from '../support/users'

test('Patient registriert sich, wird freigegeben, bucht, erhält Bestätigung und sagt ab', async ({
  page,
  browser,
}) => {
  const email = uniqueEmail('tom')
  const lastName = `Testmann-${email.split('.')[1]!.split('@')[0]}`

  await test.step('Registrieren', async () => {
    await page.goto('/registrieren')
    await page.getByLabel('Vorname').fill('Tom')
    await page.getByLabel('Nachname').fill(lastName)
    await page.getByLabel('Geburtsdatum').fill('1980-05-06')
    await page.getByLabel('E-Mail-Adresse').fill(email)
    await page.getByLabel('Passwort').fill(PATIENT_PASSWORD)
    await page.getByRole('checkbox', { name: /Datenschutzhinweise zur Kenntnis genommen/ }).click()
    const reminders = page.getByRole('checkbox', { name: /Erinnerung per E-Mail/ })
    await expect(reminders).not.toBeChecked()
    await reminders.click()
    await page.getByRole('button', { name: 'Registrieren' }).click()
    await expect(page.getByText('Vielen Dank für Ihre Registrierung')).toBeVisible()
    await login(page, email)
    await expect(page.getByRole('heading', { name: 'Ihre Freigabe steht noch aus.' })).toBeVisible()
    await expect(page.getByText('Bitte bestätigen Sie Ihre E-Mail-Adresse')).toBeVisible()
  })

  await test.step('E-Mail-Adresse bestätigen', async () => {
    const link = await mailLink(email, 'E-Mail-Adresse', /http:\/\/localhost:9100\/email-bestaetigen\?\S+/)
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

  async function openRequest() {
    await reception.goto(`${BACKEND}/cms/`)
    await reception.getByRole('link', { name: /Terminanfragen\s*\(?\d/ }).click()
    await reception.getByRole('row', { name: new RegExp(lastName) }).getByRole('link').first().click()
  }
  await test.step('Empfang bestätigt die Anfrage', async () => {
    await openRequest()
    await reception.getByRole('button', { name: 'Bestätigen' }).click()
    await expect(reception.getByText(/bestätigt/i).first()).toBeVisible()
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

  const confirmedUrl = page.url()
  await test.step('Verschiebung abgelehnt: der bestätigte Termin bleibt', async () => {
    await requestMove(page)
    await openRequest()
    await expect(reception.getByText(/Verschiebung angefragt: von .* auf/)).toBeVisible()
    await reception.getByRole('button', { name: 'Ablehnen' }).click()
    await expect(reception.getByText('Termin aktualisiert.')).toBeVisible()
    await page.reload()
    await expect(page.getByText('Termin abgelehnt')).toBeVisible()
    await page.goto(confirmedUrl)
    await expect(page.getByText('Termin bestätigt')).toBeVisible()
  })

  await test.step('Verschiebung bestätigt: nur der neue Termin bleibt', async () => {
    const time = await requestMove(page)
    const movedUrl = page.url()
    await openRequest()
    await reception.getByRole('button', { name: 'Bestätigen' }).click()
    await expect(reception.getByText('Termin aktualisiert.')).toBeVisible()
    await reception.context().close()
    await page.goto(confirmedUrl)
    await page.reload()
    await expect(page.getByText('Termin abgesagt', { exact: true }).first()).toBeVisible()
    await page.goto(movedUrl)
    await expect(page.getByText('Termin bestätigt')).toBeVisible()
    await expect(page.getByText(`${time} Uhr`).first()).toBeVisible()
  })

  await test.step('Patient sagt den Termin ab', async () => {
    await page.getByRole('button', { name: 'Termin absagen' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Termin absagen' }).click()
    await expect(page.getByText('Termin abgesagt', { exact: true }).first()).toBeVisible()
    await expect(page.getByRole('button', { name: 'Termin absagen' })).toHaveCount(0)
  })

  await test.step('Patient setzt sich auf die Warteliste und trägt sich wieder aus', async () => {
    await page.goto('/patient/calendar')
    await page.getByRole('button', { name: 'Datum auswählen' }).click()
    await page.getByRole('button', { name: 'Keine passende Zeit? Auf die Warteliste' }).click()
    await expect(page.getByText('In diesem Zeitraum sind schon Zeiten frei:')).toBeVisible()
    await page.getByRole('button', { name: 'Keine Zeit passt: auf die Warteliste setzen' }).click()
    await expect(page.getByText('Sie stehen auf der Warteliste.')).toBeVisible()
    await page.getByRole('link', { name: 'Zur Terminübersicht' }).click()
    await expect(page.getByText('Sie warten auf eine freie Zeit.')).toBeVisible()
    await page.getByRole('button', { name: /Wartelisten-Eintrag für .* entfernen/ }).click()
    await expect(page.getByTestId('waitlist-entry')).toHaveCount(0)
  })

  const newEmail = uniqueEmail('tom.neu')
  await test.step('Patient ändert die E-Mail-Adresse', async () => {
    await page.goto('/patient/settings')
    await page.getByRole('button', { name: 'E-Mail-Adresse ändern' }).click()
    await page.getByLabel('Neue E-Mail-Adresse').fill(newEmail)
    await page.getByLabel('Passwort zur Bestätigung').fill(PATIENT_PASSWORD)
    await page.getByRole('button', { name: 'Link senden' }).click()
    await expect(page.getByText(`Link an ${newEmail} gesendet`)).toBeVisible()
    await expect(page.getByText(email, { exact: true })).toBeVisible()
    const link = await mailLink(newEmail, 'neue E-Mail-Adresse', /http:\/\/localhost:9100\/email-aendern\?\S+/)
    await page.goto(link)
    await expect(page.getByText('Ihre neue E-Mail-Adresse ist bestätigt')).toBeVisible()
    expect(await mailText(email, 'E-Mail-Adresse wurde geändert')).toContain('an die Praxis')
    await page.goto('/patient/settings')
    await expect(page.getByText(newEmail, { exact: true })).toBeVisible()
  })

  await deleteMail(email)
  await deleteMail(newEmail)
})
