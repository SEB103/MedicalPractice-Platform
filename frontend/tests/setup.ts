import { config } from '@vue/test-utils'
import { applyMessages, t, tn } from '../src/i18n'

// Node >= 25 ships its own global Web Storage, which shadows jsdom's localStorage in Vitest.
// Restore jsdom's implementation so tests behave like a browser on every Node version.
const dom = (globalThis as { jsdom?: { window: Window } }).jsdom
for (const name of ['localStorage', 'sessionStorage'] as const) {
  if (dom && typeof globalThis[name]?.clear !== 'function')
    Object.defineProperty(globalThis, name, { value: dom.window[name], configurable: true })
}

// Components read texts through $t/$tn (installed by src/boot/i18n.ts in the app). Tests mount
// components without the boot files, so install the same helpers globally. German is the default.
applyMessages('de')
config.global.mocks = { ...config.global.mocks, $t: t, $tn: tn }
