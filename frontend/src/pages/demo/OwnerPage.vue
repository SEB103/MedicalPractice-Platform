<script setup lang="ts">
import { computed, ref } from 'vue'
import { useAppearanceStore } from '../../stores/appearance'
import {
  customTokens,
  defaults,
  validHex,
  paletteOptions,
  standardPrimary,
  paletteTheme,
  type Appearance,
} from '../../services/appearance'
import DemoToolbar from '../../components/DemoToolbar.vue'
import PageHeading from '../../components/PageHeading.vue'
import { t } from '../../i18n'
const owner = useAppearanceStore()
const draft = ref<Appearance>({ ...owner.config })
const message = ref('')
const paletteChoices = computed(() => paletteOptions.map((o) => ({ label: t(o.labelKey), value: o.value })))
const valid = computed(
  () => draft.value.palette !== 'custom' || validHex(draft.value.customPrimary),
)
const samples = computed(() =>
  [false, true].map((dark) => {
    const tokens = customTokens(draft.value.customPrimary, dark)
    if (draft.value.palette !== 'custom') {
      tokens.primary = standardPrimary[draft.value.palette][dark ? 1 : 0]!
      tokens['primary-on'] = dark ? '#111111' : '#ffffff'
      tokens.muted = {
        waldgruen: ['#54655b', '#bdcec1'],
        pflaume: ['#6d5d6b', '#d1bfd2'],
        stahlblau: ['#52677a', '#bed0df'],
      }[draft.value.palette][dark ? 1 : 0]!
    }
    return { dark, tokens }
  }),
)
function previewStyle(dark: boolean) {
  const palettes = {
    waldgruen: ['#f7f7f2', '#263e34', '#54655b', '#17231d', '#edf4ed', '#bdcec1'],
    pflaume: ['#fbf6f1', '#493648', '#6d5d6b', '#251f29', '#f4edf5', '#d1bfd2'],
    stahlblau: ['#f3f6f8', '#263e51', '#52677a', '#192530', '#edf4fa', '#bed0df'],
  }
  const tokens = customTokens(draft.value.customPrimary, dark)
  const p = draft.value.palette === 'custom' ? null : palettes[draft.value.palette]
  return { background: p ? p[dark ? 3 : 0] : tokens.surface, color: p ? p[dark ? 4 : 1] : tokens.ink }
}
function apply() {
  if (!valid.value) return
  owner.config = {
    ...draft.value,
    customPrimary: validHex(draft.value.customPrimary)
      ? draft.value.customPrimary
      : defaults().customPrimary,
  }
  message.value = t('owner.applied')
}
function reset() {
  owner.reset()
  draft.value = { ...owner.config }
  message.value = t('owner.reset_done')
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('owner.title')"
        :description="$t('owner.description')"
      />
      <q-banner rounded class="q-mb-lg">
        {{ $t('owner.dev_tool') }}
      </q-banner>
      <div class="row q-col-gutter-xl">
        <div class="col-12 col-md-5">
          <q-select
            v-model="draft.palette"
            outlined
            emit-value
            map-options
            :options="paletteChoices"
            :label="$t('owner.palette')"
          />
          <template v-if="draft.palette === 'custom'">
            <q-input
              v-model="draft.customPrimary"
              outlined
              :label="$t('owner.primary')"
              class="q-mt-md"
              :error="!valid"
              :error-message="$t('owner.primary_invalid')"
            />
            <q-color
              v-model="draft.customPrimary"
              format-model="hex"
              no-header
              no-footer
              class="q-mt-md"
              style="max-width: 100%"
            />
            <p class="muted q-mt-md">
              {{ $t('owner.contrast_note') }}
            </p>
          </template>
          <div class="row q-gutter-sm q-mt-lg">
            <q-btn
              color="primary"
              unelevated
              no-caps
              :label="$t('owner.apply')"
              :disable="!valid"
              @click="apply"
            />
            <q-btn flat no-caps :label="$t('owner.reset')" @click="reset" />
          </div>
          <p role="status" class="q-mt-md">
            {{ owner.storageAvailable ? message : $t('owner.no_storage') }}
          </p>
        </div>
        <div class="col-12 col-md-7">
          <h2 class="text-h6">{{ $t('owner.preview') }}</h2>
          <div
            v-for="sample in samples"
            :key="String(sample.dark)"
            class="q-pa-lg q-mb-md rounded-borders"
            :data-palette="paletteTheme[draft.palette]"
            :class="{ 'body--dark': sample.dark }"
            :style="previewStyle(sample.dark)"
          >
            <h3 class="text-h6">{{ sample.dark ? $t('common.display.dark') : $t('common.display.light') }}</h3>
            <p>{{ $t('owner.sample_text') }}</p>
            <q-btn
              no-caps
              unelevated
              :label="$t('common.action.book')"
              :style="{ background: sample.tokens.primary, color: sample.tokens['primary-on'] }"
            />
            <p class="q-mt-md q-mb-none" :style="{ color: sample.tokens.muted }">
              {{ $t('owner.sample_muted') }}
            </p>
          </div>
        </div>
      </div>
      <q-separator class="q-my-xl" />
      <h2 class="text-h6">{{ $t('owner.dev_tools') }}</h2>
      <DemoToolbar />
    </div>
  </q-page>
</template>
