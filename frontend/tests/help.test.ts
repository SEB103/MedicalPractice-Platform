// @vitest-environment jsdom
// In-app help for patients (stage F1): every page has a topic, F1/"?" shortcuts, safe text output.
import { afterEach, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import en from '../../i18n/catalog/en.json'
import de from '../../i18n/catalog/de.json'
import routes from '../src/router/routes'
import HelpText from '../src/components/HelpText.vue'
import { HELP_TOPICS } from '../src/help/topics'
import { helpTopicFor, isTypingTarget, useHelp } from '../src/composables/useHelp'
import type { RouteRecordRaw } from 'vue-router'

const catalogs: Record<string, Record<string, string>> = { en, de }

function leaves(records: RouteRecordRaw[]): RouteRecordRaw[] {
  return records.flatMap((r) => (r.children ? leaves(r.children) : r.redirect ? [] : [r]))
}

afterEach(() => {
  useHelp().close()
  document.body.innerHTML = ''
})

function key(init: KeyboardEventInit, target: EventTarget = document.body) {
  const event = new KeyboardEvent('keydown', { ...init, bubbles: true, cancelable: true })
  Object.defineProperty(event, 'target', { value: target })
  return event
}

it('test_every_route_has_help_key_in_en_and_de', () => {
  for (const route of leaves(routes)) {
    const topic = route.meta?.helpKey
    expect(topic, `route ${route.path}`).toBeTypeOf('string')
    expect(Object.keys(HELP_TOPICS)).toContain(topic)
  }
  for (const [topic, related] of Object.entries(HELP_TOPICS)) {
    for (const lang of ['en', 'de']) {
      expect(catalogs[lang]![`help.topic.${topic}.title`], `${lang} ${topic}`).toBeTruthy()
      expect(catalogs[lang]![`help.topic.${topic}.body`], `${lang} ${topic}`).toBeTruthy()
    }
    for (const other of related) expect(Object.keys(HELP_TOPICS)).toContain(other)
  }
  for (const status of ['pending', 'confirmed', 'declined', 'cancelled', 'completed', 'no_show', 'expired'])
    for (const lang of ['en', 'de']) {
      expect(catalogs[lang]![`status.${status}.explanation`]).toBeTruthy()
      expect(catalogs[lang]![`status.${status}.next`]).toBeTruthy()
    }
})

it('test_question_mark_ignored_in_inputs', () => {
  const help = useHelp()
  const input = document.createElement('input')
  const area = document.createElement('textarea')
  const editable = document.createElement('div')
  editable.contentEditable = 'true'
  Object.defineProperty(editable, 'isContentEditable', { value: true })
  for (const target of [input, area, editable]) {
    expect(isTypingTarget(target)).toBe(true)
    const event = key({ key: '?' }, target)
    expect(help.handleKey(event, { meta: { helpKey: 'booking' } })).toBe(false)
    expect(event.defaultPrevented).toBe(false)
    expect(help.isOpen.value).toBe(false)
  }
  // Outside a field "?" opens the help.
  expect(help.handleKey(key({ key: '?' }), { meta: { helpKey: 'booking' } })).toBe(true)
  expect(help.isOpen.value).toBe(true)
})

it('test_f1_opens_help_for_current_route', () => {
  const help = useHelp()
  const button = document.createElement('button')
  document.body.append(button)
  button.focus()
  const event = key({ key: 'F1' }, document.createElement('input'))
  expect(help.handleKey(event, { meta: { helpKey: 'appointments' } })).toBe(true)
  expect(event.defaultPrevented).toBe(true) // never the browser's own help
  expect(help.isOpen.value).toBe(true)
  expect(help.topic.value).toBe('appointments')

  // Esc closes and returns the focus.
  expect(help.handleKey(key({ key: 'Escape' }), { meta: {} })).toBe(true)
  expect(help.isOpen.value).toBe(false)
  expect(helpTopicFor({ meta: {} })).toBe('site')
})

it('does not open help over a dialog', () => {
  const help = useHelp()
  const dialog = document.createElement('div')
  dialog.className = 'q-dialog'
  document.body.append(dialog)
  const event = key({ key: 'F1' })
  help.handleKey(event, { meta: { helpKey: 'details' } })
  expect(event.defaultPrevented).toBe(true)
  expect(help.isOpen.value).toBe(false)
})

it('test_help_text_renders_no_html', () => {
  const w = mount(HelpText, {
    props: { text: 'First <b>bold</b> line\ncontinues.\n\n- one\n- <script>alert(1)</script>\n\nLast.' },
  })
  expect(w.findAll('p').map((p) => p.text())).toEqual(['First <b>bold</b> line continues.', 'Last.'])
  expect(w.findAll('li').map((li) => li.text())).toEqual(['one', '<script>alert(1)</script>'])
  expect(w.find('b').exists()).toBe(false)
  expect(w.find('script').exists()).toBe(false)
})
