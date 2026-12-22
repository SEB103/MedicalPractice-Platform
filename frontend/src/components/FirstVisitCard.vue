<script setup lang="ts">
// Blank questionnaire for new patients: download or print only. Nothing is filled in online.
import { firstVisit } from '../mocks/first-visit'
import { printPdf } from '../services/print'
</script>
<template>
  <q-card flat bordered class="q-pa-lg" role="region" aria-labelledby="first-visit-title">
    <div class="row items-center no-wrap q-gutter-sm q-mb-sm">
      <q-icon name="assignment" color="primary" size="28px" />
      <h2 id="first-visit-title" class="text-h6 q-my-none">Ihr erster Besuch</h2>
    </div>
    <p class="muted">{{ firstVisit.hint }}</p>
    <div v-if="firstVisit.form" class="row q-gutter-sm items-center">
      <q-btn
        color="primary"
        unelevated
        no-caps
        icon="print"
        label="Drucken"
        :aria-label="`${firstVisit.form.label} drucken`"
        @click="printPdf(firstVisit.form.url)"
      />
      <q-btn
        outline
        color="primary"
        no-caps
        icon="download"
        label="Herunterladen"
        :aria-label="`${firstVisit.form.label} herunterladen`"
        :href="firstVisit.form.url"
        download
      />
      <span class="text-caption muted">{{ firstVisit.form.label }} · {{ firstVisit.form.sizeKb }} KB</span>
    </div>
  </q-card>
</template>
