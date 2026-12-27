// Contact form: a visitor writes, the practice gets an e-mail without any content, reception reads
// the message and marks it as done. Fictional data only.
import { expect, test } from '@playwright/test'
import { staffPage } from '../support/admin'
import { deleteMail, mailText } from '../support/mailpit'
import { BACKEND } from '../support/urls'
import { RECEPTION } from '../support/users'

const PRACTICE_MAIL = 'praxis.kontakt@example.invalid' // seeded by manage.py e2e_reset

test('Besucherin schreibt über das Kontaktformular, Empfang erledigt die Nachricht', async ({ page, browser }) => {
  const name = `Erika Probe-${Date.now().toString(36)}`
  const text = 'Gibt es bei Ihnen Parkplätze?'
  await deleteMail(PRACTICE_MAIL)

  await test.step('Ohne Telefon und E-Mail nennt das Formular den Grund', async () => {
    await page.goto('/#/kontakt')
    await expect(page.getByText('Nicht für Notfälle und nicht für medizinische Angaben')).toBeVisible()
    await page.getByLabel('Name *').fill(name)
    await page.getByLabel('Ihre Nachricht *').fill(text)
    await page.getByRole('button', { name: 'Nachricht senden' }).click()
    await expect(page.getByText('damit wir antworten können')).toBeVisible()
  })

  await test.step('Rezept: Telefon ist Pflicht, die Nachricht nicht', async () => {
    await page.getByLabel('Worum geht es? *').click()
    await page.getByRole('option', { name: /Rezept oder Überweisung/ }).click()
    await expect(page.getByText('kein Medikament und keine Diagnose')).toBeVisible()
    await expect(page.getByLabel('Telefon *')).toBeVisible()
    await page.getByLabel('Worum geht es? *').click()
    await page.getByRole('option', { name: 'Organisatorische Frage' }).click()
  })

  await test.step('Senden', async () => {
    await page.getByLabel('Telefon').fill('01234 567890')
    await page.getByRole('button', { name: 'Nachricht senden' }).click()
    await expect(page.getByText('Ihre Nachricht ist in der Praxis eingegangen')).toBeInViewport()
  })

  await test.step('Die E-Mail an die Praxis nennt weder Namen noch Text', async () => {
    const mail = await mailText(PRACTICE_MAIL, 'Neue Nachricht über die Website')
    expect(mail).toContain('/cms/messages/')
    expect(mail).not.toContain(name)
    expect(mail).not.toContain(text)
  })

  await test.step('Empfang liest und erledigt die Nachricht', async () => {
    const reception = await staffPage(browser, RECEPTION)
    await reception.getByRole('link', { name: /^Nachrichten \(\d+\)$/ }).click()
    await reception.getByRole('link', { name }).click()
    await expect(reception.getByText(text)).toBeVisible()
    await reception.getByRole('button', { name: 'Als erledigt markieren' }).click()
    await expect(reception.getByText('Die Nachricht ist als erledigt markiert.')).toBeVisible()
    await expect(reception.getByRole('row', { name })).toContainText('Erledigt')
    await reception.context().close()
  })
})
