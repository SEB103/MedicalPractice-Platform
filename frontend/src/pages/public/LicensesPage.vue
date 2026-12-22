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
        title="Lizenzen & Technologien"
        eyebrow="Rechtliche Informationen"
        description="Diese Website beruht auf Open-Source-Software. Wir danken allen Beteiligten."
      />
      <h2>Im Browser ausgeführte Software</h2>
      <p class="muted">
        Folgende Pakete sind in den Programmcode dieser Website eingebaut, der an Ihren Browser
        übertragen wird. Die Lizenztexte sind vollständig wiedergegeben.
      </p>
      <q-banner v-if="unavailable" rounded class="q-mb-md">
        Die Lizenzliste wird beim Erstellen der Website erzeugt und ist in der Entwicklungsansicht
        nicht verfügbar.
      </q-banner>
      <q-inner-loading :showing="!licenses && !unavailable" />
      <q-list v-if="licenses" bordered separator class="rounded-borders q-mb-xl">
        <q-expansion-item
          v-for="item in licenses"
          :key="item.name + item.version"
          :label="`${item.name} ${item.version}`"
          :caption="item.license"
        >
          <pre class="license-text q-pa-md q-ma-none">{{ item.text || 'Kein Lizenztext im Paket enthalten.' }}</pre>
        </q-expansion-item>
      </q-list>
      <h2>Software auf dem Server</h2>
      <p class="muted">
        Diese Programme laufen nur auf dem Server der Praxis und werden nicht an Ihren Browser
        übertragen.
      </p>
      <q-list bordered separator class="rounded-borders q-mb-xl">
        <q-item v-for="item in server" :key="item.name">
          <q-item-section>{{ item.name }}</q-item-section>
          <q-item-section side>{{ item.license }}</q-item-section>
        </q-item>
      </q-list>
      <q-btn flat no-caps icon="arrow_back" to="/rechtliches" label="Zur Übersicht Rechtliches" />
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
