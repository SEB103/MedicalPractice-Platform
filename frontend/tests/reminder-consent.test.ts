// @vitest-environment jsdom
// Reminders are opt-in: the box is never ticked in advance and is not needed to register.
import { beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { QCheckbox, Quasar } from 'quasar'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import RegisterPage from '../src/pages/auth/RegisterPage.vue'
import { practiceContact } from '../src/services/practice-config'

const register = vi.fn()
vi.mock('../src/config/api', () => ({ apiMode: true }))
vi.mock('../src/services/api', () => ({ authApi: { register: (input: unknown) => register(input) } }))

const slot = { template: '<div><slot /></div>' }
const form = defineComponent({
  emits: ['submit'],
  template: '<form @submit.prevent="$emit(\'submit\')"><slot /></form>',
})

async function mountPage() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:pathMatch(.*)*', component: { template: '<div />' } }],
  })
  await router.push('/registrieren')
  return mount(RegisterPage, {
    global: {
      plugins: [pinia, router, [Quasar, { components: { QCheckbox } }]],
      stubs: { QPage: slot, QCard: slot, QCardSection: slot, QForm: form, QInput: true, QBtn: true, PageHeading: true },
    },
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  delete practiceContact.reminders
  register.mockResolvedValue(undefined)
})

it.each([false, true])('registers with reminders_consent = %s', async (ticked) => {
  const w = await mountPage()
  const [privacy, reminders] = w.findAllComponents(QCheckbox)
  expect(reminders!.text()).toContain('Erinnerung per E-Mail')
  expect(reminders!.props('modelValue')).toBe(false)
  expect(w.text()).toContain('jederzeit')
  await privacy!.trigger('click')
  if (ticked) await reminders!.trigger('click')
  await w.get('form').trigger('submit')
  await flushPromises()
  expect(register).toHaveBeenCalledWith(expect.objectContaining({ reminders_consent: ticked, privacy_accepted: true }))
})

it('asks only for consent to reminders the practice uses', async () => {
  practiceContact.reminders = { email: false, phone: true }
  const w = await mountPage()
  const [privacy, phone, ...others] = w.findAllComponents(QCheckbox)
  expect(phone!.text()).toContain('Telefon oder SMS')
  expect(others).toEqual([])
  await privacy!.trigger('click')
  await phone!.trigger('click')
  await w.get('form').trigger('submit')
  await flushPromises()
  expect(register).toHaveBeenCalledWith(
    expect.objectContaining({ reminders_consent: false, phone_reminders_consent: true }),
  )
  practiceContact.reminders = { email: false, phone: false }
  await flushPromises()
  expect((await mountPage()).findAllComponents(QCheckbox)).toHaveLength(1)
})
