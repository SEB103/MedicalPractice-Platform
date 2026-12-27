// @vitest-environment jsdom
// Addresses without "#": links from older e-mails, titles and descriptions, what search engines may index.
import { beforeEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { applyMessages, t } from '../src/i18n'
import { addressFromOldLink } from '../src/router/old-links'
import { applyPageMeta, pageMeta } from '../src/router/page-meta'
import routes from '../src/router/routes'

vi.mock('../src/config/api', () => ({ apiMode: true }))

const practice = {
  specialty: 'Allgemeinmedizin',
  services: [
    { id: '7', title: 'Beratung', description: 'Ein ruhiges Gespräch.' },
    { id: '8', title: 'Kontrolle', description: '' },
  ],
}
const router = createRouter({ history: createMemoryHistory(), routes })
const meta = (path: string) => pageMeta(router.resolve(path), practice)
const robots = () => document.querySelector<HTMLMetaElement>('meta[name="robots"]')?.content
const description = () => document.querySelector<HTMLMetaElement>('meta[name="description"]')?.content

beforeEach(() => {
  applyMessages('de')
  document.head.innerHTML = ''
})

it('old-hash-link-redirects', async () => {
  expect(addressFromOldLink('#/einladung?token=abc:1-_x')).toBe('/einladung?token=abc:1-_x')
  expect(addressFromOldLink('#/')).toBe('/')
  // A page section is not an old address, and an old link never leaves the website.
  expect(addressFromOldLink('#main-content')).toBeUndefined()
  expect(addressFromOldLink('')).toBeUndefined()
  expect(addressFromOldLink('#//example.invalid/x')).toBe('/example.invalid/x')
  expect(addressFromOldLink('#/\\example.invalid')).toBe('/example.invalid')

  const visited = createRouter({ history: createMemoryHistory(), routes: [{ path: '/:p(.*)*', component: {} }] })
  visited.beforeEach((to) => addressFromOldLink(to.hash))
  await visited.push('/#/passwort-neu?uid=MQ&token=abc')
  expect(visited.currentRoute.value.path).toBe('/passwort-neu')
  expect(visited.currentRoute.value.query).toEqual({ uid: 'MQ', token: 'abc' })
  expect(visited.currentRoute.value.hash).toBe('')
})

it('gives every public page its own title and description', () => {
  const pages = router.getRoutes().filter((r) => r.meta.descriptionKey && !r.path.includes(':'))
  expect(pages.length).toBeGreaterThan(10)
  const metas = pages.map((r) => meta(r.path))
  expect(new Set(metas.map((m) => m.title)).size).toBe(pages.length)
  expect(new Set(metas.map((m) => m.description)).size).toBe(pages.length)
  for (const m of metas) {
    expect(m.indexed).toBe(true)
    expect(m.description, m.title).not.toContain('seo.')
    expect(m.description!.length, m.title).toBeLessThanOrEqual(160)
  }
  expect(meta('/').title).toBe(`${t('brand.name')} · Allgemeinmedizin`)
  expect(meta('/kontakt').title).toBe(`Kontakt · ${t('brand.name')}`)
})

it('describes an appointment type with its own text', () => {
  expect(meta('/leistungen/7')).toMatchObject({
    title: `Beratung · ${t('brand.name')}`, description: 'Ein ruhiges Gespräch.', indexed: true,
  })
  expect(meta('/leistungen/8').description).toContain(t('brand.name'))
  expect(meta('/leistungen/999').indexed).toBe(false)
})

it('keeps the patient area, sign-in and unknown pages out of search engines', () => {
  for (const path of ['/anmelden', '/registrieren', '/einladung', '/passwort-neu', '/patient/overview', '/gibt-es-nicht']) {
    applyPageMeta(meta(path))
    expect(robots(), path).toBe('noindex')
  }
  applyPageMeta(meta('/kontakt'))
  expect(robots()).toBeUndefined()
  expect(description()).toBe(meta('/kontakt').description)
  applyPageMeta(meta('/anmelden'))
  expect(description()).toBeUndefined()
})
