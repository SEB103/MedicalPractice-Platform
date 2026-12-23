<script setup lang="ts">
import { computed, ref } from 'vue'
import { gettingStartedHidden, hideGettingStarted } from '../services/getting-started'
// "Erste Schritte" on the dashboard: shown to approved patients until their first appointment.
const props = defineProps<{ hasAppointments: boolean }>()
const hidden = ref(gettingStartedHidden())
const steps = computed(() => [
  { key: 'account', done: true },
  { key: 'approved', done: true },
  { key: 'book', done: props.hasAppointments },
])
const visible = computed(() => !hidden.value && !props.hasAppointments)
function hide() {
  hideGettingStarted()
  hidden.value = true
}
</script>
<template>
  <q-card v-if="visible" flat bordered class="q-pa-lg" data-testid="getting-started">
    <div class="row items-center justify-between">
      <h2 class="text-h6 q-my-none">{{ $t('getting_started.title') }}</h2>
      <q-btn flat dense no-caps :label="$t('getting_started.hide')" @click="hide" />
    </div>
    <ol class="getting-started-steps q-pl-none q-mt-md">
      <li v-for="step in steps" :key="step.key" class="row items-center q-gutter-sm q-mb-sm">
        <q-icon
          :name="step.done ? 'check_circle' : 'radio_button_unchecked'"
          :color="step.done ? 'positive' : 'primary'"
          size="22px"
          role="img"
          :aria-label="step.done ? $t('getting_started.done') : $t('getting_started.open')"
        />
        <span>{{ $t(`getting_started.step.${step.key}`) }}</span>
      </li>
    </ol>
    <q-btn color="primary" unelevated no-caps to="/patient/calendar" :label="$t('getting_started.book')" />
  </q-card>
</template>
<style scoped>
.getting-started-steps {
  list-style: none;
}
</style>
