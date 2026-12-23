<script setup lang="ts">
import { computed } from 'vue'
import PageHeading from '../../components/PageHeading.vue'
import { apiMode } from '../../config/api'
import { APPEARANCE_KEY } from '../../stores/appearance'
import { STORAGE_KEY } from '../../services/persistence'
import { STORAGE_KEY as LANGUAGE_KEY, t } from '../../i18n'
import { GETTING_STARTED_KEY } from '../../services/getting-started'

// Keep in sync with the code: Django session/CSRF cookies and the localStorage keys.
const entries = computed(() =>
  [
    { name: 'sessionid', key: 'session' },
    { name: 'csrftoken', key: 'csrf' },
    { name: STORAGE_KEY, key: 'display' },
    { name: APPEARANCE_KEY, key: 'palette' },
    { name: LANGUAGE_KEY, key: 'language' },
    { name: GETTING_STARTED_KEY, key: 'getting_started' },
  ].map((e) => ({
    name: e.name,
    kind: t(`storage.entry.${e.key}.kind`),
    purpose: t(`storage.entry.${e.key}.purpose`),
    duration: t(`storage.entry.${e.key}.duration`),
  })),
)
const columns = computed(() =>
  (['name', 'kind', 'purpose', 'duration'] as const).map((name) => ({
    name,
    label: t(`storage.column.${name}`),
    field: name,
    align: 'left' as const,
  })),
)
</script>
<template>
  <q-page class="page-space">
    <div class="content-width article-copy">
      <PageHeading
        :title="$t('legal.hub.page.storage.title')"
        :eyebrow="$t('legal.links.nav_label')"
        :description="$t('storage.description')"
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
      <h2>{{ $t('storage.no_banner.title') }}</h2>
      <p class="muted">
        {{ $t('storage.no_banner.text') }}
      </p>
      <h2>{{ $t('storage.health.title') }}</h2>
      <p class="muted">
        {{ $t('storage.health.text') }}
      </p>
      <p v-if="!apiMode" class="text-caption muted">
        {{ $t('storage.demo_note', { key: STORAGE_KEY }) }}
      </p>
      <h2>{{ $t('storage.delete.title') }}</h2>
      <p class="muted">
        {{ $t('storage.delete.text') }}
      </p>
      <q-btn flat no-caps icon="arrow_back" to="/rechtliches" :label="$t('legal.back_to_hub')" />
    </div>
  </q-page>
</template>
