<script setup lang="ts">
// Blank questionnaire for new patients: download or print only. Nothing is filled in online.
import { firstVisit } from '../mocks/first-visit'
import { printPdf } from '../services/print'
</script>
<template>
  <q-card v-if="firstVisit.hint || firstVisit.form" flat bordered class="q-pa-lg" role="region" aria-labelledby="first-visit-title">
    <div class="row items-center no-wrap q-gutter-sm q-mb-sm">
      <q-icon name="assignment" color="primary" size="28px" />
      <h2 id="first-visit-title" class="text-h6 q-my-none">{{ $t('first_visit.title') }}</h2>
    </div>
    <p class="muted">{{ firstVisit.hint }}</p>
    <div v-if="firstVisit.form" class="row q-gutter-sm items-center">
      <q-btn
        color="primary"
        unelevated
        no-caps
        icon="print"
        :label="$t('common.action.print')"
        :aria-label="$t('first_visit.print_label', { form: firstVisit.form.label })"
        @click="printPdf(firstVisit.form.url)"
      />
      <q-btn
        outline
        color="primary"
        no-caps
        icon="download"
        :label="$t('common.action.download')"
        :aria-label="$t('first_visit.download_label', { form: firstVisit.form.label })"
        :href="firstVisit.form.url"
        download
      />
      <span class="text-caption muted">{{ $t('first_visit.file_info', { form: firstVisit.form.label, size: firstVisit.form.sizeKb }) }}</span>
    </div>
  </q-card>
</template>
