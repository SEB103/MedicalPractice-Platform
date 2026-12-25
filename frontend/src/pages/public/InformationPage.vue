<script setup lang="ts">
import PageHeading from '../../components/PageHeading.vue'
import FirstVisitCard from '../../components/FirstVisitCard.vue'
import { patientInformation } from '../../mocks/patient-information'
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('info.title')"
        :eyebrow="$t('nav.public.patient_info')"
        :description="$t('info.description')"
      />
      <FirstVisitCard class="q-mb-xl" />
      <q-card flat class="soft-panel q-pa-lg q-mb-xl">
        <h2 class="section-title">{{ $t('info.rights.title') }}</h2>
        <p class="muted">
          {{ $t('info.rights.text') }}
        </p>
        <q-btn
          outline
          color="primary"
          no-caps
          to="/patientendatenschutz"
          :label="$t('info.rights.link')"
        />
        <q-btn flat no-caps to="/barrierefreiheit" :label="$t('legal.links.accessibility')" />
      </q-card>
      <q-list v-if="patientInformation.faq.length" bordered separator class="rounded-borders" role="presentation">
        <q-expansion-item v-for="item in patientInformation.faq" :key="item.q" :label="item.q" header-class="q-py-md">
          <q-card>
            <q-card-section class="muted">{{ item.a }}</q-card-section>
          </q-card>
        </q-expansion-item>
      </q-list>
      <q-btn
        color="primary"
        unelevated
        no-caps
        to="/termine"
        :label="$t('auth.pending.free_slots')"
        class="q-mt-lg"
      />
    </div>
  </q-page>
</template>
