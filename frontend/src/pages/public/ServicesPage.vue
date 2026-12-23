<script setup lang="ts">
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import PracticeMedia from '../../components/PracticeMedia.vue'
const demo = useDemoStore()
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <div class="row q-col-gutter-xl items-center q-mb-xl">
        <div class="col-12 col-md-7">
          <PageHeading
            :title="$t('services.title')"
            :eyebrow="$t('services.eyebrow')"
            :description="demo.practice.specialty"
          />
          <p class="public-intro muted">
            {{ $t('services.intro') }}
          </p>
          <q-btn outline no-caps color="primary" to="/termine" :label="$t('services.find_slot')" />
        </div>
        <div class="col-12 col-md-5">
          <PracticeMedia :asset="demo.content.hero.image" :ratio="1.45" />
        </div>
      </div>
      <section :aria-label="$t('services.overview_label')">
        <article
          v-for="(service, i) in demo.practice.services"
          :key="service.id"
          class="service-feature"
        >
          <div class="service-number">0{{ i + 1 }}</div>
          <div>
            <h2 class="q-mb-md">{{ service.title }}</h2>
            <p class="muted text-body1">{{ service.description }}</p>
            <div class="row q-gutter-sm">
              <q-chip outline icon="schedule">{{ $t('services.duration_demo', { minutes: service.durationMinutes ?? 30 }) }}</q-chip>
              <q-chip outline icon="person_outline">{{ $t('brand.doctor_name') }}</q-chip>
            </div>
          </div>
          <q-btn
            flat
            no-caps
            color="primary"
            :to="'/leistungen/' + service.id"
            :label="$t('services.details')"
            icon-right="arrow_forward"
          />
        </article>
      </section>
      <div class="section-space row q-col-gutter-xl">
        <div class="col-12 col-md-6">
          <h2 class="section-title">{{ $t('services.which.title') }}</h2>
          <p class="muted">
            {{ $t('services.which.text') }}
          </p>
          <q-btn
            flat
            no-caps
            color="primary"
            to="/patienteninformationen"
            :label="$t('services.which.faq')"
            icon-right="arrow_forward"
          />
        </div>
        <div class="col-12 col-md-6">
          <q-card flat class="soft-panel q-pa-lg">
            <h2 class="text-h6">{{ $t('services.transparency.title') }}</h2>
            <p class="muted q-mb-none">
              {{ $t('services.transparency.text') }}
            </p>
          </q-card>
        </div>
      </div>
    </div>
  </q-page>
</template>
