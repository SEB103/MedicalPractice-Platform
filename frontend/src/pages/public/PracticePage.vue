<script setup lang="ts">
import { isFilled } from '../../i18n'
import PageHeading from '../../components/PageHeading.vue'
import PracticeMedia from '../../components/PracticeMedia.vue'
import { useDemoStore } from '../../stores/demo'
const demo = useDemoStore()
const steps = ['service', 'date', 'check', 'send']
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('practice.title')"
        :eyebrow="$t('nav.public.practice')"
        :description="$t('practice.description')"
      />
      <div v-if="demo.content.gallery.length" class="row q-col-gutter-lg">
        <div
          v-for="(asset, i) in demo.content.gallery"
          :key="asset.id"
          :class="i === 0 ? 'col-12 col-md-8' : 'col-12 col-md-4'"
        >
          <PracticeMedia :asset="asset" :ratio="i === 0 ? 1.7 : 0.84" />
        </div>
      </div>
      <section class="section-space row q-col-gutter-xl">
        <div class="col-12 col-md-5">
          <p class="eyebrow text-primary">{{ $t('practice.steps.eyebrow') }}</p>
          <h2 class="section-title">{{ $t('practice.steps.title') }}</h2>
          <p class="muted">
            {{ $t('practice.steps.text') }}
          </p>
          <q-btn
            color="primary"
            unelevated
            no-caps
            to="/termine"
            :label="$t('auth.pending.free_slots')"
          />
        </div>
        <div class="col-12 col-md-7">
          <q-timeline color="primary">
            <q-timeline-entry
              v-for="(step, i) in steps"
              :key="step"
              :title="$t(`practice.steps.${step}.title`)"
              :subtitle="$t('practice.steps.step', { n: i + 1 })"
            >
              <p class="muted">{{ $t(`practice.steps.${step}.text`) }}</p>
            </q-timeline-entry>
          </q-timeline>
        </div>
      </section>
      <div class="row q-col-gutter-lg">
        <div class="col-12 col-md-6">
          <q-card flat bordered class="q-pa-lg full-height">
            <h2 class="text-h6">{{ $t('practice.organisation.title') }}</h2>
            <p class="muted">
              {{ $t('practice.organisation.text') }}
            </p>
            <q-btn flat no-caps color="primary" to="/patient/appointments" :label="$t('nav.patient.appointments')" />
          </q-card>
        </div>
        <div v-if="isFilled('practice.access.text')" class="col-12 col-md-6">
          <q-card flat bordered class="q-pa-lg full-height">
            <h2 class="text-h6">{{ $t('practice.access.title') }}</h2>
            <p class="muted">
              {{ $t('practice.access.text') }}
            </p>
            <q-btn flat no-caps color="primary" to="/kontakt" :label="$t('practice.access.link')" />
          </q-card>
        </div>
      </div>
    </div>
  </q-page>
</template>
