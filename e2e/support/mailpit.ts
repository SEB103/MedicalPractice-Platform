import { expect } from '@playwright/test'

// Mailpit HTTP API (https://mailpit.axllent.org/docs/api-v1/): only fictional test mail.
const MAILPIT = process.env.MAILPIT_URL ?? 'http://127.0.0.1:8025'

interface Summary {
  ID: string
  Subject: string
}

async function search(to: string): Promise<Summary[]> {
  const response = await fetch(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:"${to}"`)}`)
  return ((await response.json()) as { messages: Summary[] }).messages
}

/** Waits for a mail to `to` whose subject contains `subject` and returns its plain text. */
export async function mailText(to: string, subject: string): Promise<string> {
  let found: Summary | undefined
  await expect
    .poll(async () => (found = (await search(to)).find((m) => m.Subject.includes(subject))), {
      timeout: 15_000,
      message: `Mail "${subject}" an ${to}`,
    })
    .toBeTruthy()
  const message = await fetch(`${MAILPIT}/api/v1/message/${found!.ID}`)
  return ((await message.json()) as { Text: string }).Text
}

/** First link in that mail matching `pattern`. */
export async function mailLink(to: string, subject: string, pattern: RegExp): Promise<string> {
  const text = await mailText(to, subject)
  const link = text.match(pattern)?.[0]
  expect(link, `Link ${pattern} in "${subject}"`).toBeTruthy()
  return link!
}

/** Removes the mails of one test address. */
export async function deleteMail(to: string): Promise<void> {
  const ids = (await search(to)).map((m) => m.ID)
  if (ids.length)
    await fetch(`${MAILPIT}/api/v1/messages`, {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ IDs: ids }),
    })
}
