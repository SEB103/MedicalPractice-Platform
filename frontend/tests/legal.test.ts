// @vitest-environment jsdom
// Legal section: links on every layout, no health data in localStorage, licence collection.
import { expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import LegalLinks from '../src/components/LegalLinks.vue'
import { initialState, storedState } from '../src/services/persistence'
import { packageOf } from '../build/third-party-licenses'

it('keeps appointments and role out of browser storage in API mode', () => {
  const state = { ...initialState(), role: 'approved' as const, mode: 'dark' as const }
  const api = storedState(state, true)
  expect(api.appointments).toEqual([])
  expect(api.role).toBe('visitor')
  expect(api.mode).toBe('dark')
  expect(JSON.stringify(api)).not.toMatch(/"service"/)
  // The static demo keeps its synthetic appointments.
  expect(storedState(state, false)).toBe(state)
})

it('links Impressum, Datenschutz and Rechtliches', async () => {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:pathMatch(.*)*', component: { template: '<div />' } }],
  })
  const w = mount(LegalLinks, {
    global: {
      plugins: [router],
      stubs: { 'q-btn': { props: ['to', 'label'], template: '<a :href="to">{{ label }}</a>' } },
    },
  })
  const links = Object.fromEntries(w.findAll('a').map((a) => [a.text(), a.attributes('href')]))
  expect(links).toMatchObject({ Impressum: '/impressum', Datenschutz: '/datenschutz', Rechtliches: '/rechtliches' })
  expect(w.find('nav').attributes('aria-label')).toBe('Rechtliche Informationen')
})

it('maps bundled module ids to npm packages', () => {
  expect(packageOf('C:\\app\\node_modules\\vue\\dist\\vue.js')?.slice(1)).toEqual(['vue', 'dist'])
  expect(packageOf('/app/node_modules/@quasar/extras/roboto-font/x.css?inline')?.slice(1)).toEqual([
    '@quasar/extras',
    'roboto-font',
  ])
  expect(packageOf('\0/a/node_modules/x/node_modules/pinia/index.mjs')?.[1]).toBe('pinia')
  expect(packageOf('/app/src/main.ts')).toBeNull()
})
