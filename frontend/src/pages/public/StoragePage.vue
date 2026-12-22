<script setup lang="ts">
import PageHeading from '../../components/PageHeading.vue'
import { apiMode } from '../../config/api'
import { APPEARANCE_KEY } from '../../stores/appearance'
import { STORAGE_KEY } from '../../services/persistence'

// Keep in sync with the code: Django session/CSRF cookies and the two localStorage keys.
const entries = [
  {
    name: 'sessionid',
    kind: 'Cookie (nur nach der Anmeldung, nicht per Skript lesbar)',
    purpose: 'Hält Sie im Patientenportal angemeldet.',
    duration: 'Bis zur Abmeldung, längstens 2 Wochen',
  },
  {
    name: 'csrftoken',
    kind: 'Cookie (beim ersten Absenden eines Formulars)',
    purpose: 'Schützt Formulare wie Anmeldung und Terminanfrage vor Missbrauch durch fremde Websites.',
    duration: '1 Jahr',
  },
  {
    name: STORAGE_KEY,
    kind: 'Lokaler Speicher im Browser',
    purpose: 'Merkt sich die gewählte Darstellung (hell, dunkel oder wie das System). Keine Termine, keine Gesundheitsdaten.',
    duration: 'Bis Sie die Websitedaten im Browser löschen',
  },
  {
    name: APPEARANCE_KEY,
    kind: 'Lokaler Speicher im Browser',
    purpose: 'Merkt sich die Farbpalette der Website.',
    duration: 'Bis Sie die Websitedaten im Browser löschen',
  },
]
const columns = [
  { name: 'name', label: 'Name', field: 'name', align: 'left' as const },
  { name: 'kind', label: 'Art', field: 'kind', align: 'left' as const },
  { name: 'purpose', label: 'Zweck', field: 'purpose', align: 'left' as const },
  { name: 'duration', label: 'Speicherdauer', field: 'duration', align: 'left' as const },
]
</script>
<template>
  <q-page class="page-space">
    <div class="content-width article-copy">
      <PageHeading
        title="Cookies & Speicher"
        eyebrow="Rechtliche Informationen"
        description="Diese Website speichert nur, was für die von Ihnen genutzten Funktionen technisch notwendig ist."
      />
      <q-table
        flat
        bordered
        wrap-cells
        :rows="entries"
        :columns="columns"
        row-key="name"
        hide-pagination
        :rows-per-page-options="[0]"
        class="q-mb-xl"
      />
      <h2>Warum es kein Cookie-Banner gibt</h2>
      <p class="muted">
        Für unbedingt erforderliche Speicherungen ist nach § 25 Abs. 2 Nr. 2 TDDDG keine Einwilligung
        nötig. Analyse-, Werbe- oder Social-Media-Dienste, Schriftarten von fremden Servern und
        eingebettete Karten oder Videos verwenden wir nicht. Kartenlinks öffnen den Kartendienst erst
        nach Ihrem Klick in einem neuen Fenster.
      </p>
      <h2>Termin- und Gesundheitsdaten</h2>
      <p class="muted">
        Ihre Termine werden nur auf dem Server der Praxis gespeichert und nach der Anmeldung jeweils
        neu geladen. Sie bleiben nicht im Browser zurück, auch nicht nach dem Schließen des Fensters.
      </p>
      <p v-if="!apiMode" class="text-caption muted">
        Hinweis zur Vorschau: In dieser Demonstration ohne Server speichert der Browser zusätzlich
        erfundene Beispieltermine unter {{ STORAGE_KEY }}.
      </p>
      <h2>Selbst löschen</h2>
      <p class="muted">
        Cookies und lokalen Speicher können Sie jederzeit in den Einstellungen Ihres Browsers für
        diese Website löschen. Danach sind Sie abgemeldet und die Standarddarstellung gilt wieder.
      </p>
      <q-btn flat no-caps icon="arrow_back" to="/rechtliches" label="Zur Übersicht Rechtliches" />
    </div>
  </q-page>
</template>
