<script setup lang="ts">
// Consent to the reminders the practice uses: optional, never ticked in advance.
import { computed } from 'vue'
import { practiceContact } from '../services/practice-config'

const email = defineModel<boolean>('email', { required: true })
const phone = defineModel<boolean>('phone', { required: true })
const offered = computed(() => practiceContact.reminders ?? { email: true, phone: false })
</script>

<template>
  <div v-if="offered.email || offered.phone">
    <div v-if="offered.email">
      <q-checkbox v-model="email" :label="$t('auth.reminders.consent')" aria-describedby="reminder-consent-hint" />
    </div>
    <div v-if="offered.phone">
      <q-checkbox v-model="phone" :label="$t('auth.reminders.phone_consent')" aria-describedby="reminder-consent-hint" />
    </div>
    <p id="reminder-consent-hint" class="muted q-ml-sm q-mb-none">{{ $t('auth.reminders.hint') }}</p>
  </div>
</template>
