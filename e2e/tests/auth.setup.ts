import { test as setup } from '@playwright/test'
import { authFile, loginWithTwoFactor, staffContext } from '../support/admin'
import { DOCTOR, RECEPTION } from '../support/users'

// Each staff member logs in once per run (password + authenticator code); the tests reuse the
// session. A second login within the same 30-second window would reuse a code, which django-otp
// rightly refuses.
for (const email of [DOCTOR, RECEPTION]) {
  setup(`Anmeldung mit Zwei-Faktor-Code: ${email}`, async ({ browser }) => {
    const context = await browser.newContext(staffContext)
    const page = await context.newPage()
    await loginWithTwoFactor(page, email)
    await context.storageState({ path: authFile(email) })
    await context.close()
  })
}
