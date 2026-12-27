// @vitest-environment jsdom
// Invitation page: shows the invited address, accepts, handles invalid links (API mocked, fictional data).
import { beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import InvitationPage from '../src/pages/auth/InvitationPage.vue'
import { ApiError } from '../src/services/http'

const invitation = vi.fn()
const acceptInvitation = vi.fn()
vi.mock('../src/config/api', () => ({ apiMode: true }))
vi.mock('../src/services/api', () => ({
  authApi: {
    invitation: (token: string) => invitation(token),
    acceptInvitation: (...input: unknown[]) => acceptInvitation(...input),
  },
  roleFor: () => 'approved',
}))

const input = defineComponent({
  props: ['modelValue', 'label'],
  emits: ['update:modelValue'],
  template:
    '<label>{{ label }}<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" /></label>',
})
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
  await router.push('/einladung?token=abc')
  await router.isReady()
  const w = shallowMount(InvitationPage, {
    global: {
      plugins: [pinia, router],
      renderStubDefaultSlot: true,
      stubs: { QInput: input, QForm: form },
    },
  })
  await flushPromises()
  return { w, router }
}

beforeEach(() => vi.clearAllMocks())

it('shows the invited address and signs the patient in', async () => {
  invitation.mockResolvedValue({ email: 'erika@example.invalid' })
  acceptInvitation.mockResolvedValue({
    email: 'erika@example.invalid',
    email_verified: true,
    patient: null,
  })
  const { w, router } = await mountPage()
  expect(invitation).toHaveBeenCalledWith('abc')
  expect(w.html()).toContain('erika@example.invalid')
  const inputs = w.findAll('input')
  await inputs[inputs.length - 1]!.setValue('Demo-Passwort-2026!')
  await w.get('form').trigger('submit')
  await flushPromises()
  expect(acceptInvitation).toHaveBeenCalledWith('abc', 'Demo-Passwort-2026!', {
    reminders_consent: false,
    phone_reminders_consent: false,
  })
  expect(router.currentRoute.value.path).toBe('/patient/overview')
})

it('explains invalid links and existing accounts', async () => {
  invitation.mockRejectedValueOnce(new ApiError(400, 'invalid_token', 'Der Link ist ungültig.'))
  expect((await mountPage()).w.text()).toContain('ungültig oder abgelaufen')
  invitation.mockRejectedValueOnce(new ApiError(409, 'account_exists', 'Konto vorhanden.'))
  expect((await mountPage()).w.text()).toContain('bereits ein Website-Konto')
})
