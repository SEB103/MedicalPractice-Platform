// Practice journey: reception enters a patient, books free time from the admin calendar, moves it to
// another free time with one click, invites the patient; the patient sets a password from the e-mail link and sees the time.
import { expect, test } from '@playwright/test'
import { staffPage } from '../support/admin'
import { deleteMail, mailLink } from '../support/mailpit'
import { BACKEND } from '../support/urls'
import { PATIENT_PASSWORD, RECEPTION, uniqueEmail } from '../support/users'

test('Empfang trägt Patientin ein, bucht im Kalender, lädt ein; Patientin sieht den Termin', async ({
  page,
  browser,
}) => {
  const email = uniqueEmail('erika')
  const lastName = `Musterfrau-${email.split('.')[1]!.split('@')[0]}`
  const reception = await staffPage(browser, RECEPTION)
  let patientId = ''
  let time = ''
  let day = ''

  await test.step('Empfang legt die Patientin an', async () => {
    await reception.goto(`${BACKEND}/cms/patients/new/`)
    await reception.getByLabel('Vorname').fill('Erika')
    await reception.getByLabel('Nachname').fill(lastName)
    await reception.getByLabel('Geburtsdatum').fill('1975-03-04')
    await reception.getByRole('textbox', { name: 'E-Mail' }).fill(email)
    await reception.getByRole('button').filter({ hasText: 'Erstellen' }).click()
    await reception.goto(`${BACKEND}/cms/patients/?q=${lastName}`)
    await reception.getByRole('link', { name: lastName }).click()
    patientId = reception.url().match(/\/(\d+)\/?$/)?.[1] ?? ''
    expect(patientId).not.toBe('')
  })

  await test.step('Empfang bucht freie Zeit aus dem Kalender', async () => {
    await reception.goto(`${BACKEND}/cms/calendar/`)
    const free = reception.getByRole('link', { name: /frei/ })
    // Late on a Sunday the current week has no free time left.
    if ((await free.count()) === 0) await reception.getByRole('link', { name: /Nächste Woche/ }).click()
    const first = free.first()
    time = ((await first.getAttribute('title')) ?? '').slice(0, 5)
    day = ((await first.getAttribute('href')) ?? '').match(/start=(\d{4}-\d\d-\d\d)/)?.[1] ?? ''
    expect(day).not.toBe('')
    expect(time).toMatch(/^\d\d:\d\d$/)
    await first.click()
    await reception.getByLabel('Patient', { exact: true }).selectOption(patientId)
    await reception.getByLabel('Terminart').selectOption({ label: 'Beratung' })
    await reception.getByRole('button').filter({ hasText: 'Erstellen' }).click()
    await expect(reception.getByText(/erstellt|gespeichert|hinzugefügt/i).first()).toBeVisible()
  })

  await test.step('Empfang verschiebt den Termin mit einem Klick auf eine freie Zeit', async () => {
    await reception.goto(`${BACKEND}/cms/calendar/?week=${day}`)
    await reception.getByRole('link', { name: new RegExp(lastName) }).click()
    // The next day: free all day in the seeded practice, whatever the time of the run.
    const next = new Date(`${day}T12:00:00Z`)
    next.setUTCDate(next.getUTCDate() + 1)
    day = next.toISOString().slice(0, 10)
    const picker = reception.getByTestId('slot-picker')
    await picker.getByLabel('Tag').fill(day)
    const free = picker.getByRole('button', { name: '15:00' })
    await free.click()
    await expect(free).toHaveAttribute('aria-pressed', 'true')
    await expect(reception.getByLabel('Neuer Beginn')).toHaveValue(`${day}T15:00`)
    await reception.getByRole('button', { name: 'Verschieben' }).click()
    await expect(reception.getByText('Termin aktualisiert.')).toBeVisible()
    time = '15:00'
  })

  await test.step('Tagesliste zeigt den Termin', async () => {
    await reception.goto(`${BACKEND}/cms/calendar/day/${day}/print/`)
    const row = reception.getByRole('row').filter({ hasText: `${lastName}, Erika` })
    await expect(row).toContainText(time)
    await expect(row).toContainText('04.03.1975')
    await expect(reception.getByText('Vertraulich — nach Gebrauch vernichten.')).toBeVisible()
  })

  await test.step('Empfang lädt die Patientin zur Website ein', async () => {
    await reception.goto(`${BACKEND}/cms/patients/?q=${lastName}`)
    await reception.getByRole('link', { name: lastName }).click()
    await reception.getByRole('button', { name: 'Zur Website einladen' }).click()
    await expect(reception.getByText('Einladung gesendet.')).toBeVisible()
    await reception.context().close()
  })

  await test.step('Patientin richtet ihr Konto ein und sieht den Termin', async () => {
    const link = await mailLink(email, 'Einladung', /http:\/\/localhost:9100\/#\/einladung\S+/)
    await page.goto(link)
    await page.getByLabel('Passwort').fill(PATIENT_PASSWORD)
    await page.getByRole('checkbox', { name: /Datenschutzhinweise zur Kenntnis genommen/ }).click()
    await page.getByRole('button', { name: 'Konto einrichten' }).click()
    await expect(page).toHaveURL(/#\/patient\/overview/)
    await expect(page.getByText(`${time} Uhr`).first()).toBeVisible()
  })

  await deleteMail(email)
})
