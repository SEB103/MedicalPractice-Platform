// @vitest-environment jsdom
// Contact form of the website (API call mocked, fictional data).
import { beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import { defineComponent } from 'vue'
import ContactForm from '../src/components/ContactForm.vue'
import { applySharedContent } from '../src/services/cms-content'
import { practiceContact } from '../src/services/practice-config'
import { ApiError } from '../src/services/http'
import type { ContentDto } from '../src/services/api'

const send = vi.hoisted(() => vi.fn())
vi.mock('../src/services/api', () => ({ contactApi: { send } }))

const field = defineComponent({
  props: ['modelValue', 'label', 'errorMessage', 'rules'],
  emits: ['update:modelValue'],
  template:
    '<label>{{ label }}<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />{{ errorMessage }}</label>',
})
const slot = { template: '<div><slot /></div>' }
const form = defineComponent({
  emits: ['submit'],
  template: '<form @submit.prevent="$emit(\'submit\')"><slot /></form>',
})
const stubs = { QInput: field, QSelect: field, QForm: form, QCard: slot, QBanner: slot, QBtn: true, RouterLink: slot }
const open = () => shallowMount(ContactForm, { global: { stubs } })
const rulesOf = (wrapper: ReturnType<typeof open>, label: string) =>
  wrapper.findAllComponents(field).find((f) => (f.props('label') as string).startsWith(label))!.props('rules') as unknown[]

beforeEach(() => {
  send.mockReset()
})

it('warns first, sends the message and thanks', async () => {
  send.mockResolvedValue({ detail: 'message_received' })
  const wrapper = open()
  expect(wrapper.text()).toContain('Nicht für Notfälle')
  const [, name, phone, , message] = wrapper.findAll('input')
  await name!.setValue('Erika Musterfrau')
  await phone!.setValue('01234 567890')
  await message!.setValue('Gibt es Parkplätze?')
  await wrapper.find('form').trigger('submit')
  await flushPromises()
  expect(send).toHaveBeenCalledWith({
    topic: 'organisation',
    name: 'Erika Musterfrau',
    phone: '01234 567890',
    email: '',
    message: 'Gibt es Parkplätze?',
    website: '',
  })
  expect(wrapper.find('form').exists()).toBe(false)
  expect(wrapper.find('[role="status"]').text()).toContain('Vielen Dank')
})

it('asks for a phone number and no medical details when a prescription is needed', async () => {
  const wrapper = open()
  expect(rulesOf(wrapper, 'Telefon')).toHaveLength(0)
  expect(rulesOf(wrapper, 'Ihre Nachricht')).toHaveLength(1)
  await wrapper.find('input').setValue('prescription')
  expect(rulesOf(wrapper, 'Telefon')).toHaveLength(1)
  expect(rulesOf(wrapper, 'Wann erreichen wir Sie')).toHaveLength(0)
  expect(wrapper.text()).toContain('kein Medikament und keine Diagnose')
})

it('keeps the text and shows the reason when the message is refused', async () => {
  send.mockRejectedValue(new ApiError(400, 'validation_error', 'Bitte prüfen', { email: ['Adresse fehlt'] }))
  const wrapper = open()
  await wrapper.findAll('input')[4]!.setValue('Mein Text')
  await wrapper.find('form').trigger('submit')
  await flushPromises()
  expect(wrapper.text()).toContain('Adresse fehlt')
  expect(wrapper.find('[role="alert"]').text()).toBe('Bitte prüfen')
  expect((wrapper.findAll('input')[4]!.element as HTMLInputElement).value).toBe('Mein Text')
})

it('hides the trap from people and appears only when the practice switched the form on', () => {
  const trap = open().find('input[name="website"]')
  expect(trap.attributes('tabindex')).toBe('-1')
  expect(trap.element.closest('[aria-hidden="true"]')).not.toBeNull()

  const content = (contact: object) => ({ contact, faq: [], legal: {} }) as unknown as ContentDto
  expect(practiceContact.formEnabled).toBeFalsy()
  applySharedContent(content({ form_enabled: true }), null)
  expect(practiceContact.formEnabled).toBe(true)
  applySharedContent(content({}), null)
  expect(practiceContact.formEnabled).toBe(false)
})
