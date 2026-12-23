import { defineBoot } from '#q-app'
import { t, tn } from '../i18n'
import { loadLanguage, storedLanguage } from '../i18n/loader'

declare module 'vue' {
  interface ComponentCustomProperties {
    $t: typeof t
    $tn: typeof tn
  }
}

// Before every other boot file: route titles, error texts and the first render need the texts.
export default defineBoot(async ({ app }) => {
  app.config.globalProperties.$t = t
  app.config.globalProperties.$tn = tn
  await loadLanguage(storedLanguage())
})
