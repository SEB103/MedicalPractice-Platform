<script setup lang="ts">
// Consent to reminder e-mails: optional, never ticked in advance.
const agreed = defineModel<boolean>({ required: true })
</script>

<template>
  <div>
    <q-checkbox v-model="agreed" :label="$t('auth.reminders.consent')" aria-describedby="reminder-consent-hint" />
    <p id="reminder-consent-hint" class="muted q-ml-sm q-mb-none">{{ $t('auth.reminders.hint') }}</p>
  </div>
</template>
