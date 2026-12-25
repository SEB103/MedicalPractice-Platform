<script setup lang="ts">
import { computed } from 'vue'
import { apiMode } from '../config/api'
import { consultationHours, practiceContact as contact, phoneLink } from '../services/practice-config'
const firstOpen = computed(() => consultationHours.value.find(([, hours]) => /\d/.test(hours)))
</script>
<template>
  <div class="q-mt-lg">
    <div class="row q-gutter-sm">
      <q-btn
        v-if="contact.phone"
        flat
        no-caps
        icon="call"
        :href="phoneLink(contact.phone)"
        :label="contact.phoneNotice && !apiMode ? $t('contact.quick.phone_demo', { phone: contact.phone }) : contact.phone"
      />
      <q-btn v-else flat no-caps icon="call" to="/kontakt" :label="$t('contact.quick.options')" />
      <q-btn flat no-caps icon="schedule" to="/kontakt" :label="$t('contact.quick.hours')" />
    </div>
    <p v-if="contact.phoneNotice" class="text-caption muted">{{ contact.phoneNotice }}</p>
    <p v-if="firstOpen" class="text-body2 muted q-mt-sm">
      {{ $t('contact.quick.first_hours', { days: firstOpen[0], hours: firstOpen[1] }) }}
    </p>
  </div>
</template>
