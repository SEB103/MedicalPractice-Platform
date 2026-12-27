import { defineRouter } from '#q-app'
import { createRouter, createWebHistory } from 'vue-router'
import { nextTick, watch } from 'vue'
import routes from './routes'
import { protectedRedirect } from './guard'
import { addressFromOldLink } from './old-links'
import { applyPageMeta, pageMeta } from './page-meta'
import { useDemoStore } from '../stores/demo'
export default defineRouter(({ store }) => {
  const router = createRouter({
    history: createWebHistory(import.meta.env.QUASAR_VUE_ROUTER_BASE),
    routes,
    scrollBehavior: () => ({ top: 0 }),
  })
  router.beforeEach((to) => {
    const address = addressFromOldLink(to.hash)
    if (address) return address
    const redirect = protectedRedirect(to.path, useDemoStore(store).state.role)
    if (redirect) return { path: redirect, query: { next: to.fullPath } }
  })
  // Follows the page, the language and texts or appointment types that arrive later.
  watch(() => pageMeta(router.currentRoute.value, useDemoStore(store).practice), applyPageMeta)
  router.afterEach(async () => {
    await nextTick()
    const heading = document.querySelector<HTMLElement>('h1')
    if (heading) {
      heading.tabIndex = -1
      heading.focus({ preventScroll: true })
    }
  })
  return router
})
