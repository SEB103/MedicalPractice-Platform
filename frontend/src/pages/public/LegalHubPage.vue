<script setup lang="ts">
import PageHeading from '../../components/PageHeading.vue'
const pages = [
  { to: '/impressum', icon: 'badge', key: 'imprint' },
  { to: '/datenschutz', icon: 'shield', key: 'privacy' },
  { to: '/patientendatenschutz', icon: 'medical_information', key: 'patient_privacy' },
  { to: '/cookies', icon: 'cookie', key: 'storage' },
  { to: '/barrierefreiheit', icon: 'accessibility_new', key: 'accessibility' },
  { to: '/lizenzen', icon: 'code', key: 'licenses' },
]
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('legal.links.hub')"
        :eyebrow="$t('legal.links.nav_label')"
        :description="$t('legal.hub.description')"
      />
      <ul class="q-pl-md q-mb-xl">
        <li>{{ $t('legal.hub.point_cookies') }}</li>
        <li>{{ $t('legal.hub.point_third_party') }}</li>
        <li>{{ $t('legal.hub.point_browser') }}</li>
        <li>{{ $t('legal.hub.point_delete') }}</li>
      </ul>
      <div class="row q-col-gutter-md">
        <div v-for="page in pages" :key="page.to" class="col-12 col-sm-6 col-md-4">
          <q-card flat bordered class="full-height">
            <q-item clickable :to="page.to" class="q-pa-md full-height">
              <q-item-section avatar><q-icon :name="page.icon" color="primary" size="md" /></q-item-section>
              <q-item-section>
                <q-item-label class="text-subtitle1">{{ $t(`legal.hub.page.${page.key}.title`) }}</q-item-label>
                <q-item-label caption>{{ $t(`legal.hub.page.${page.key}.text`) }}</q-item-label>
              </q-item-section>
            </q-item>
          </q-card>
        </div>
      </div>
    </div>
  </q-page>
</template>
