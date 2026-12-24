import { defineConfig, devices } from '@playwright/test'
import base from './playwright.config'

// Screenshots for docs/images (tests/docs-screenshots.spec.ts, tag @docs) against the same
// fictional e2e stack as the browser tests: `npm run docs:screenshots` from the repository root.
export default defineConfig({
  ...base,
  testIgnore: undefined,
  projects: [
    { name: 'setup', testMatch: /auth\.setup\.ts/ },
    { name: 'docs', use: { ...devices['Desktop Chrome'] }, testMatch: /docs-screenshots\.spec\.ts/, dependencies: ['setup'] },
  ],
})
