<script setup lang="ts">
// German is the default; the choice is stored in this browser (see "Cookies & Speicher").
import { LANGUAGES, type Language } from '../i18n'
import { useLanguage } from '../composables/useLanguage'
const { language, setLanguage } = useLanguage()
const switching = defineModel<boolean>('busy', { default: false })
async function choose(lang: Language) {
  switching.value = true
  try {
    await setLanguage(lang)
  } finally {
    switching.value = false
  }
}
</script>
<template>
  <div class="language-switch row no-wrap items-center" role="group" :aria-label="$t('language.switch_label')">
    <q-btn
      v-for="lang in LANGUAGES"
      :key="lang"
      flat
      dense
      no-caps
      size="sm"
      :lang="lang"
      :label="$t(`language.short.${lang}`)"
      :aria-label="$t(`language.name.${lang}`)"
      :aria-pressed="language === lang"
      :class="{ 'text-weight-bold text-primary': language === lang }"
      @click="choose(lang)"
    />
  </div>
</template>
