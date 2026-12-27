// @vitest-environment jsdom
// Waiting list: form on the booking page and entries of the patient (API calls mocked, fictional data).
import { beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import { defineComponent } from 'vue'
import WaitlistCard from '../src/components/WaitlistCard.vue'
import WaitlistForm from '../src/components/WaitlistForm.vue'
import { ApiError } from '../src/services/http'

const api = vi.hoisted(() => ({ list: vi.fn(), join: vi.fn(), waitFurther: vi.fn(), leave: vi.fn() }))
vi.mock('../src/services/api', () => ({
  waitlistApi: api,
  berlinDate: (iso: string) => iso.slice(0, 10),
}))

const button = defineComponent({
  props: ['label'],
  emits: ['click'],
  template: '<button type="button" @click="$emit(\'click\')">{{ label }}</button>',
})
const input = defineComponent({
  props: ['modelValue', 'label'],
  emits: ['update:modelValue'],
  template:
    '<label>{{ label }}<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" /></label>',
})
const slot = { template: '<div><slot /></div>' }
const form = defineComponent({
  emits: ['submit'],
  template: '<form @submit.prevent="$emit(\'submit\')"><slot /></form>',
})
const stubs = { QBtn: button, QInput: input, QForm: form, QCard: slot, QCardSection: slot, QBanner: slot }
const entry = {
  id: 7,
  service: { id: 3, title: 'Beratung' },
  date_from: '2027-03-01',
  date_to: '2027-03-31',
  created_at: '2027-02-20T10:00:00+01:00',
  notified_at: '2027-02-25T10:00:00+01:00',
}

beforeEach(() => Object.values(api).forEach((mock) => mock.mockReset()))

async function openForm(emailVerified = true) {
  const wrapper = shallowMount(WaitlistForm, {
    props: {
      serviceId: '3',
      available: { '2027-03-05': ['09:00'], '2027-03-08': [], '2027-04-02': ['10:00'] },
      today: '2027-02-28',
      horizonDays: 31,
      emailVerified,
    },
    global: { stubs },
  })
  await wrapper.find('button').trigger('click')
  return wrapper
}

it('offers free times of the period first and sends the chosen period', async () => {
  api.join.mockResolvedValue(entry)
  const wrapper = await openForm()
  const free = wrapper.find('[data-testid="waitlist-free"]')
  expect(free.findAll('button')).toHaveLength(1) // 5 March; 8 March is full, 2 April is later
  await free.find('button').trigger('click')
  expect(wrapper.emitted('choose')).toEqual([['2027-03-05']])

  await wrapper.findAll('input')[0]!.setValue('2027-03-06')
  expect(wrapper.find('[data-testid="waitlist-free"]').exists()).toBe(false)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
  expect(api.join).toHaveBeenCalledWith('3', '2027-03-06', '2027-03-31')
  expect(wrapper.text()).toContain('Sie stehen auf der Warteliste')
})

it('says that an unconfirmed address gets no e-mails', async () => {
  expect((await openForm()).find('[data-testid="waitlist-unconfirmed"]').exists()).toBe(false)
  expect((await openForm(false)).text()).toContain('bestätigen Sie zuerst Ihre E-Mail-Adresse')
})

it('shows the reason when the entry is refused', async () => {
  api.join.mockRejectedValue(new ApiError(400, 'validation_error', 'Prüfen', { date_to: ['Bitte anderer Zeitraum'] }))
  const wrapper = await openForm()
  await wrapper.find('form').trigger('submit')
  await flushPromises()
  expect(wrapper.text()).toContain('Bitte anderer Zeitraum')
})

it('lets the patient wait further and leave the list', async () => {
  api.list.mockResolvedValue([entry])
  api.waitFurther.mockResolvedValue({ ...entry, notified_at: null })
  api.leave.mockResolvedValue(undefined)
  const wrapper = shallowMount(WaitlistCard, { global: { stubs } })
  await flushPromises()
  const labels = () => wrapper.findAll('button').map((b) => b.text())
  expect(labels()).toEqual(['Freie Zeiten ansehen', 'Weiter warten', 'Entfernen'])
  await wrapper.findAll('button')[1]!.trigger('click')
  await flushPromises()
  expect(wrapper.text()).toContain('Sie warten auf eine freie Zeit')
  expect(labels()).toEqual(['Entfernen'])
  await wrapper.find('button').trigger('click')
  await flushPromises()
  expect(api.leave).toHaveBeenCalledWith(7)
  expect(wrapper.find('section').exists()).toBe(false)
})
