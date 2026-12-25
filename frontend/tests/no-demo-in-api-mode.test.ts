// @vitest-environment jsdom
// A real practice site must never show texts of the fictional demo practice, whatever the CMS holds.
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { defineComponent, h, nextTick } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import type { Language } from '../src/i18n'

const FORBIDDEN = /demo|fikti|fictional|erfunden|invented|synthet|prototyp|Linden|Göppingen|Mustermann|ergänzen|\[Add/i
const PATHS = [
  '/', '/leistungen', '/leistungen/1', '/ueber-mich', '/praxis', '/kontakt', '/patienteninformationen', '/impressum',
  '/datenschutz', '/patientendatenschutz', '/barrierefreiheit', '/rechtliches', '/cookies', '/hilfe', '/anmelden',
  '/registrieren', '/passwort-vergessen', '/freigabe', '/termine', '/gibt-es-nicht', '/patient/overview',
  '/patient/appointments', '/patient/calendar', '/patient/details/7', '/patient/details/999', '/patient/profile',
  '/patient/settings',
]
const service = { id: 1, title: 'Beratung', description: '', icon: '', duration_minutes: 30 }
const appointment = {
  id: 7, service, start: '2099-05-04T09:00:00+02:00', end: '2099-05-04T09:30:00+02:00', status: 'requested',
  decline_reason: '', replaces: null, can_change: true,
}
const me = {
  email: 'erika@example.invalid', email_verified: true, language: 'de',
  patient: {
    first_name: 'Erika', last_name: 'Beispiel', birth_date: '1980-05-17', status: 'approved', account_linked: false,
    first_visit: true, phone: '', street: '', postal_code: '', city: '', reminders_enabled: true,
  },
}
const RESPONSES: Record<string, unknown> = {
  'me/': me, 'services/': [service], 'appointments/': [appointment],
  'practice/schedule/': { weekly: [], closures: [], special_hours: [], slot_step_minutes: 15, buffer_minutes: 10, horizon_days: 90 },
  'availability/': { service: 1, duration_minutes: 30, days: [] },
}

vi.mock('quasar', () => ({
  useQuasar: () => ({ screen: { lt: { sm: false }, gt: { sm: true } }, notify: vi.fn(), dialog: vi.fn() }),
  Lang: { set: vi.fn() },
  Dark: { set: vi.fn() },
}))

// Every Quasar component shows its text props and all its slots, so nothing visible is missed.
const plain = defineComponent({
  inheritAttrs: false,
  setup: (_, { attrs, slots }) => () =>
    h('div', [
      ...['label', 'title', 'subtitle', 'caption', 'hint', 'placeholder', 'aria-label', 'alt', 'modelValue', 'model-value']
        .map((name) => attrs[name])
        .filter((value) => typeof value === 'string')
        .map((value) => h('span', value as string)),
      ...Object.entries(slots)
        .filter(([name]) => name !== 'error' && name !== 'loading')
        .map(([, slot]) => { try { return slot!({}) } catch { return [] } }),
    ]),
})
const NAMES = ['Avatar', 'Badge', 'Banner', 'Btn', 'BtnToggle', 'Card', 'CardActions', 'CardSection', 'Checkbox', 'Chip', 'Date',
  'Dialog', 'Drawer', 'ExpansionItem', 'Footer', 'Form', 'Header', 'Icon', 'Img', 'Input', 'Item', 'ItemLabel', 'ItemSection',
  'Layout', 'List', 'Menu', 'Page', 'PageContainer', 'Select', 'Separator', 'Skeleton', 'Space', 'Spinner', 'Step', 'Stepper',
  'StepperNavigation', 'Tab', 'Tabs', 'RouteTab', 'Timeline', 'TimelineEntry', 'Toggle', 'Toolbar', 'ToolbarTitle', 'Tooltip',
  'InnerLoading', 'Markup', 'OptionGroup', 'Radio', 'Td', 'Tr', 'Table']

async function visit(mode: 'http' | 'mock', lang: Language) {
  vi.resetModules()
  vi.doMock('../src/config/api', () => ({ apiMode: mode === 'http' }))
  // The CMS is unreachable or empty: exactly then the built-in texts used to appear.
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    const path = new URL(url, 'http://localhost').pathname.replace('/api/v1/', '')
    return path in RESPONSES
      ? new Response(JSON.stringify(RESPONSES[path]), { status: 200 })
      : new Response('{}', { status: 503 })
  }))
  const i18n = await import('../src/i18n')
  const { loadLanguage } = await import('../src/i18n/loader')
  const { applyDemoLanguage } = await import('../src/mocks/demo-language')
  const { useDemoStore } = await import('../src/stores/demo')
  const routes = (await import('../src/router/routes')).default
  applyDemoLanguage(lang)
  await loadLanguage(lang)
  const pinia = createPinia()
  setActivePinia(pinia)
  const demo = useDemoStore()
  if (mode === 'http') {
    await Promise.allSettled([demo.refreshMe(), demo.loadPractice()])
    await demo.loadContent().catch(() => undefined)
  } else demo.state.role = 'approved'
  await demo.loadPublicContent(demo.state.theme)
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/')
  const wrapper = mount({ template: '<router-view />' }, {
    global: {
      plugins: [pinia, router],
      mocks: { $t: i18n.t, $tn: i18n.tn, $q: { screen: { lt: { sm: false }, gt: { sm: true } } } },
      stubs: Object.fromEntries(NAMES.map((name) => [`Q${name}`, plain])),
      directives: { ripple: {}, closePopup: {} },
    },
  })
  const pages: Record<string, string> = {}
  for (const path of mode === 'http' ? PATHS : ['/', '/patient/overview']) {
    await router.push(path)
    await flushPromises()
    await nextTick()
    pages[path] = `${wrapper.text()} ${[...wrapper.element.parentElement!.querySelectorAll('[aria-label]')].map((e) => e.getAttribute('aria-label')).join(' ')}`
  }
  wrapper.unmount()
  return pages
}

beforeEach(() => localStorage.clear())

describe.each(['de', 'en'] as const)('texts in %s', (lang) => {
  it('a real practice site shows no demo or placeholder text, even without CMS content', async () => {
    const pages = await visit('http', lang)
    const found = Object.entries(pages).flatMap(([path, text]) => {
      const hit = FORBIDDEN.exec(text)
      return hit ? [`${path}: …${text.slice(Math.max(0, hit.index - 50), hit.index + 40)}…`] : []
    })
    expect(found).toEqual([])
    for (const [path, text] of Object.entries(pages)) expect(text.length, path).toBeGreaterThan(80)
  }, 60_000)

  it('the public demo still says that it is a demonstration', async () => {
    const pages = await visit('mock', lang)
    for (const text of Object.values(pages)) expect(text).toMatch(lang === 'de' ? /Fiktive Demonstrationspraxis/ : /Fictional demonstration practice/)
    expect(pages['/']).toContain('Praxis Linden')
  }, 60_000)
})
