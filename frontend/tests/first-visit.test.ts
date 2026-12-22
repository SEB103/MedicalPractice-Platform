// @vitest-environment jsdom
// First-visit card: hint always, print/download only when the practice uploaded a blank form.
import { afterEach, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import FirstVisitCard from '../src/components/FirstVisitCard.vue'
import { firstVisit } from '../src/mocks/first-visit'
import { applySharedContent } from '../src/services/cms-content'
import { printPdf } from '../src/services/print'
import type { ContentDto } from '../src/services/api'

const stubs = {
  'q-card': { template: '<section><slot /></section>' },
  'q-icon': true,
  'q-btn': {
    props: ['label', 'href', 'download'],
    emits: ['click'],
    template: '<a :href="href" :download="download" @click="$emit(\'click\')">{{ label }}</a>',
  },
}

afterEach(() => {
  firstVisit.form = null
  document.body.innerHTML = ''
})

it('shows the hint and offers print and download only with a form', async () => {
  const w = mount(FirstVisitCard, { global: { stubs } })
  expect(w.text()).toContain('Versichertenkarte')
  expect(w.findAll('a')).toHaveLength(0)

  applySharedContent(
    {
      contact: {},
      faq: [],
      legal: {},
      first_visit: { hint: 'Bitte früher kommen.', form: { label: 'Anamnesebogen (PDF)', url: '/documents/1/bogen.pdf', size_kb: 7 } },
    } as unknown as ContentDto,
    null,
  )
  await w.vm.$nextTick()
  expect(w.text()).toContain('Bitte früher kommen.')
  const [print, download] = w.findAll('a')
  expect(print!.text()).toBe('Drucken')
  expect(download!.attributes('href')).toBe('/documents/1/bogen.pdf')
  expect(download!.attributes()).toHaveProperty('download')
  await print!.trigger('click')
  expect(document.querySelector('iframe')?.getAttribute('src')).toBe('/documents/1/bogen.pdf')
})

it('falls back to a new tab when the frame cannot print', () => {
  const open = vi.spyOn(window, 'open').mockReturnValue(null)
  printPdf('/documents/2/bogen.pdf')
  const frame = document.querySelector('iframe')!
  Object.defineProperty(frame, 'contentWindow', { value: { focus() {}, print() { throw new Error('blocked') } } })
  frame.onload!(new Event('load'))
  expect(open).toHaveBeenCalledWith('/documents/2/bogen.pdf', '_blank', 'noopener')
})
