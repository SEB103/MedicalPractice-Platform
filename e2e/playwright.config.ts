import { defineConfig, devices } from '@playwright/test'
import { FRONTEND } from './support/urls'

// Browser tests against Django + PostgreSQL (database medicalpractice_e2e, recreated by
// `manage.py e2e_reset` before the server starts) and the Quasar dev server in API mode.
// E-mails go to Mailpit (deployment/compose.dev.yml locally, a service container in CI).
const python = process.env.E2E_PYTHON ?? (process.platform === 'win32' ? '.venv\\Scripts\\python.exe' : 'python')

const djangoEnv = {
  ...process.env,
  E2E: '1',
  DJANGO_DEBUG: '1',
  POSTGRES_DB: 'medicalpractice_e2e',
  POSTGRES_PASSWORD: process.env.POSTGRES_PASSWORD ?? 'local-dev-only',
  EMAIL_HOST: process.env.EMAIL_HOST ?? '127.0.0.1',
  EMAIL_PORT: process.env.EMAIL_PORT ?? '1025',
  FRONTEND_BASE_URL: FRONTEND,
  API_AUTH_THROTTLE_RATE: '1000/min',
  API_AVAILABILITY_THROTTLE_RATE: '1000/min',
} as Record<string, string>

export default defineConfig({
  testDir: './tests',
  // Documentation screenshots run only with playwright.docs.config.ts (npm run docs:screenshots).
  testIgnore: /docs-screenshots\.spec\.ts/,
  // One shared practice calendar: run tests one after another.
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  timeout: 90_000,
  expect: { timeout: 10_000 },
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : [['list']],
  use: {
    baseURL: FRONTEND,
    locale: 'de-DE',
    timezoneId: 'Europe/Berlin',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'setup', testMatch: /auth\.setup\.ts/ },
    { name: 'desktop', use: { ...devices['Desktop Chrome'] }, dependencies: ['setup'] },
    { name: 'phone', use: { ...devices['Pixel 7'] }, testMatch: /patient-journey\.spec\.ts/, dependencies: ['setup'] },
  ],
  webServer: [
    {
      command: `${python} manage.py e2e_reset && ${python} manage.py runserver 127.0.0.1:8100 --noreload`,
      cwd: '../backend',
      url: 'http://127.0.0.1:8100/api/v1/health/',
      env: djangoEnv,
      reuseExistingServer: false,
      timeout: 180_000,
      stdout: 'ignore',
      stderr: 'pipe',
    },
    {
      command: 'npx quasar dev --port 9100',
      cwd: '../frontend',
      url: FRONTEND,
      env: { ...process.env, MEDICALPRACTICE_API: 'http', MEDICALPRACTICE_API_TARGET: 'http://127.0.0.1:8100' } as Record<string, string>,
      reuseExistingServer: false,
      timeout: 180_000,
    },
  ],
})
