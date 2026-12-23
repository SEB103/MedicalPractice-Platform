<script setup lang="ts">
import { onMounted, ref } from 'vue'
import PageHeading from '../../components/PageHeading.vue'

interface License {
  name: string
  version: string
  license: string
  text: string
}
// Server software is not delivered to the browser; listed for transparency.
const server = [
  { name: 'Python', license: 'PSF-2.0' },
  { name: 'Django', license: 'BSD-3-Clause' },
  { name: 'Django REST framework', license: 'BSD-3-Clause' },
  { name: 'Wagtail CMS', license: 'BSD-3-Clause' },
  { name: 'drf-spectacular', license: 'BSD-3-Clause' },
  { name: 'psycopg', license: 'LGPL-3.0' },
  { name: 'PostgreSQL', license: 'PostgreSQL License' },
]
const licenses = ref<License[] | null>(null)
const unavailable = ref(false)
onMounted(async () => {
  try {
    // Written by the production build (build/third-party-licenses.ts); missing in `quasar dev`.
    const response = await fetch('third-party-licenses.json')
    licenses.value = (await response.json()) as License[]
  } catch {
    unavailable.value = true
  }
})
</script>
<template>
  <q-page class="page-space">
    <div class="content-width article-copy">
      <PageHeading
        :title="$t('legal.hub.page.licenses.title')"
        :eyebrow="$t('legal.links.nav_label')"
        :description="$t('licenses.description')"
      />
      <h2>{{ $t('licenses.browser.title') }}</h2>
      <p class="muted">
        {{ $t('licenses.browser.text') }}
      </p>
      <q-banner v-if="unavailable" rounded class="q-mb-md">
        {{ $t('licenses.unavailable') }}
      </q-banner>
      <q-inner-loading :showing="!licenses && !unavailable" />
      <q-list v-if="licenses" bordered separator class="rounded-borders q-mb-xl">
        <q-expansion-item
          v-for="item in licenses"
          :key="item.name + item.version"
          :label="`${item.name} ${item.version}`"
          :caption="item.license"
        >
          <pre class="license-text q-pa-md q-ma-none">{{ item.text || $t('licenses.no_text') }}</pre>
        </q-expansion-item>
      </q-list>
      <h2>{{ $t('licenses.server.title') }}</h2>
      <p class="muted">
        {{ $t('licenses.server.text') }}
      </p>
      <q-list bordered separator class="rounded-borders q-mb-xl">
        <q-item v-for="item in server" :key="item.name">
          <q-item-section>{{ item.name }}</q-item-section>
          <q-item-section side>{{ item.license }}</q-item-section>
        </q-item>
      </q-list>
      <q-btn flat no-caps icon="arrow_back" to="/rechtliches" :label="$t('legal.back_to_hub')" />
    </div>
  </q-page>
</template>
<style scoped>
.license-text {
  white-space: pre-wrap;
  font-size: 0.8rem;
  max-height: 24rem;
  overflow: auto;
}
</style>
