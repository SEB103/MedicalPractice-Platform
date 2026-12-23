import { defineRouter } from '#q-app'
import { createRouter, createWebHashHistory } from 'vue-router'
import { nextTick, watch } from 'vue'
import type { RouteLocationNormalized } from 'vue-router'
import routes from './routes'
import { protectedRedirect } from './guard'
import { useDemoStore } from '../stores/demo'
import { language, t } from '../i18n'
export default defineRouter(({ store }) => {
  const router = createRouter({
    history: createWebHashHistory(),
    routes,
    scrollBehavior: () => ({ top: 0 }),
  })
  router.beforeEach((to) => {
    const redirect = protectedRedirect(to.path, useDemoStore(store).state.role)
    if (redirect) return { path: redirect, query: { next: to.fullPath } }
  })
  const setTitle = (to: RouteLocationNormalized) => {
    const site = t('route.site_suffix')
    const page = typeof to.meta.titleKey === 'string' ? t(to.meta.titleKey) : site
    document.title = `${page} · ${site}`
  }
  watch(language, () => setTitle(router.currentRoute.value))
  router.afterEach(async (to) => {
    setTitle(to)
    await nextTick()
    const heading = document.querySelector<HTMLElement>('h1')
    if (heading) {
      heading.tabIndex = -1
      heading.focus({ preventScroll: true })
    }
  })
  return router
})
