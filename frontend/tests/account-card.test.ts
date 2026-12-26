// @vitest-environment jsdom
// Account card: e-mail confirmation hint and account deletion (API calls mocked, fictional data).
import { beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { defineComponent } from 'vue'
import AccountCard from '../src/components/AccountCard.vue'
import ChangeEmailForm from '../src/components/ChangeEmailForm.vue'
import { ApiError } from '../src/services/http'
import { useDemoStore } from '../src/stores/demo'

const notify = vi.fn()
const logout = vi.fn()
const deleteAccount = vi.fn()
const changeEmail = vi.fn()
vi.mock('quasar', () => ({ useQuasar: () => ({ notify }) }))
vi.mock('../src/composables/useSession', () => ({ useSession: () => ({ logout }) }))
vi.mock('../src/services/api', () => ({
  authApi: {
    deleteAccount: (password: string) => deleteAccount(password),
    resendVerification: vi.fn(),
    changeEmail: (email: string, password: string) => changeEmail(email, password),
  },
}))

const button = defineComponent({
  props: ['label'],
  emits: ['click'],
  template: '<button type="button" @click="$emit(\'click\')">{{ label }}<slot /></button>',
})
const input = defineComponent({
  props: ['modelValue', 'label', 'errorMessage'],
  emits: ['update:modelValue'],
  template:
    '<label>{{ label }}<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" /><em>{{ errorMessage }}</em></label>',
})
const form = defineComponent({
  emits: ['submit'],
  template: '<form @submit.prevent="$emit(\'submit\')"><slot /></form>',
})

function mountCard(emailVerified: boolean, status: 'approved' | 'pending') {
  const pinia = createPinia()
  setActivePinia(pinia)
  useDemoStore().me = {
    email: 'max@example.invalid',
    email_verified: emailVerified,
    language: 'de',
    patient: {
      first_name: 'Max',
      last_name: 'Mustermann',
      birth_date: '1980-05-17',
      status,
      account_linked: false,
      first_visit: false,
    },
  }
  return shallowMount(AccountCard, {
    global: {
      plugins: [pinia],
      renderStubDefaultSlot: true,
      stubs: {
        QBtn: button,
        QInput: input,
        QForm: form,
        QDialog: { template: '<div><slot /></div>' },
      },
      directives: { ClosePopup: {} },
    },
  })
}

beforeEach(() => {
  vi.clearAllMocks()
})

it('asks to confirm the address only while it is unconfirmed', () => {
  expect(mountCard(false, 'pending').text()).toContain('noch nicht bestätigt')
  expect(mountCard(true, 'approved').text()).not.toContain('noch nicht bestätigt')
})

it('explains what stays with the practice and deletes with the password', async () => {
  const w = mountCard(true, 'approved')
  expect(w.text()).toContain('Patientenakte und bisherige Termine bleiben in der Praxis')
  deleteAccount.mockRejectedValueOnce(
    new ApiError(400, 'validation_error', 'Bitte prüfen Sie Ihre Eingaben.', {
      password: ['Das Passwort ist nicht korrekt.'],
    }),
  )
  const forms = w.findAll('form')
  const deleteForm = forms[forms.length - 1]!
  await deleteForm.get('input').setValue('falsch')
  await deleteForm.trigger('submit')
  await flushPromises()
  expect(deleteAccount).toHaveBeenCalledWith('falsch')
  expect(w.text()).toContain('Das Passwort ist nicht korrekt.')
  expect(logout).not.toHaveBeenCalled()

  deleteAccount.mockResolvedValueOnce(undefined)
  await deleteForm.trigger('submit')
  await flushPromises()
  expect(logout).toHaveBeenCalledOnce()
})

it('tells a not yet approved patient that the registration is deleted', () => {
  expect(mountCard(true, 'pending').text()).toContain(
    'Registrierungsdaten werden ebenfalls gelöscht',
  )
})

it('sends the link for a new address and shows field errors', async () => {
  mountCard(true, 'approved') // sets up the store
  const w = shallowMount(ChangeEmailForm, {
    props: { openLabel: 'E-Mail-Adresse ändern …' },
    global: { renderStubDefaultSlot: true, stubs: { QBtn: button, QInput: input, QForm: form } },
  })
  await w.get('button').trigger('click')
  const [email, password] = w.findAll('input')
  await email!.setValue(' max.neu@example.invalid ')
  await password!.setValue('falsch')
  changeEmail.mockRejectedValueOnce(
    new ApiError(400, 'validation_error', 'Bitte prüfen Sie Ihre Eingaben.', {
      password: ['Das Passwort ist nicht korrekt.'],
    }),
  )
  await w.get('form').trigger('submit')
  await flushPromises()
  expect(w.text()).toContain('Das Passwort ist nicht korrekt.')

  changeEmail.mockResolvedValueOnce(undefined)
  await w.get('form').trigger('submit')
  await flushPromises()
  expect(changeEmail).toHaveBeenLastCalledWith('max.neu@example.invalid', 'falsch')
  expect(w.text()).toContain('Link an max.neu@example.invalid gesendet')
  expect(w.find('form').exists()).toBe(false)
})
