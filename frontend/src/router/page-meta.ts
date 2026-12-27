/** Title and description of a page, and whether search engines may index it. */
import type { RouteLocationNormalizedLoaded } from 'vue-router'
import { apiMode } from '../config/api'
import { t } from '../i18n'

export interface PageMeta {
  title: string
  description?: string
  indexed: boolean
}

interface Practice {
  specialty: string
  services: { id: string; title: string; description?: string }[]
}

/**
 * Only pages with a `descriptionKey` (routes.ts) are for search engines; sign-in, links from e-mails,
 * the patient area and unknown addresses are not. `backend/cms/search_engines.py` lists the same pages.
 */
export function pageMeta(
  to: Pick<RouteLocationNormalizedLoaded, 'path' | 'params' | 'meta'>,
  practice: Practice,
): PageMeta {
  const site = t('route.site_suffix')
  const page = typeof to.meta.titleKey === 'string' ? t(to.meta.titleKey) : site
  const text = typeof to.meta.descriptionKey === 'string' ? t(to.meta.descriptionKey) : undefined
  if (to.path === '/')
    return { title: [site, practice.specialty].filter(Boolean).join(' · '), description: text, indexed: true }
  if (to.path.startsWith('/leistungen/') && text) {
    const service = practice.services.find((s) => s.id === String(to.params.id))
    if (!service) return { title: `${page} · ${site}`, indexed: false }
    return { title: `${service.title} · ${site}`, description: service.description || text, indexed: true }
  }
  return { title: `${page} · ${site}`, description: text, indexed: text !== undefined }
}

function setMeta(name: string, content?: string) {
  let element = document.head.querySelector<HTMLMetaElement>(`meta[name="${name}"]`)
  if (!content) return element?.remove()
  if (!element) {
    element = document.createElement('meta')
    element.name = name
    document.head.append(element)
  }
  element.content = content
}

export function applyPageMeta(meta: PageMeta) {
  document.title = meta.title
  setMeta('description', meta.description)
  // The static demo is never indexed: its index.html says so on every page.
  if (apiMode) setMeta('robots', meta.indexed ? undefined : 'noindex')
}
