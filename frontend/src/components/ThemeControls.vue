<script setup lang="ts">
import { computed } from 'vue'
import { useDemoStore } from '../stores/demo'
import { modes } from '../mocks/practice'
import { demoToolsEnabled } from '../config/demo'
import { t } from '../i18n'
const demo = useDemoStore()
const modeOptions = computed(() => modes.map((m) => ({ label: t(m.labelKey), value: m.value })))
</script>
<template>
  <div class="q-gutter-md">
    <q-select
      v-model="demo.state.mode"
      outlined
      emit-value
      map-options
      :options="modeOptions"
      :label="$t('common.display.label')"
    />
    <template v-if="demoToolsEnabled">
      <q-separator />
      <q-btn
        v-close-popup
        flat
        no-caps
        icon="palette"
        :label="$t('demo.toolbar.appearance_link')"
        to="/demo/erscheinungsbild"
        class="full-width"
        align="left"
      />
    </template>
  </div>
</template>
