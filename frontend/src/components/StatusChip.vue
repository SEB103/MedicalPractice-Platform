<script setup lang="ts">
import type { AppointmentStatus } from '../types/domain'
import { statusColors } from '../mocks/practice'
defineProps<{ status: AppointmentStatus }>()
</script>
<template>
  <!-- Tap/click explains the status and what happens next (stage F1). -->
  <q-chip
    dense
    square
    clickable
    :color="statusColors[status]"
    text-color="white"
    icon-right="help_outline"
    :aria-label="$t('status.explain', { status: $t(`status.${status}`) })"
    aria-haspopup="dialog"
    @click.stop.prevent
  >
    {{ $t(`status.${status}`) }}
    <q-menu anchor="bottom left" self="top left" max-width="320px">
      <div class="q-pa-md" role="dialog" :aria-label="$t(`status.${status}`)" data-testid="status-explanation">
        <p class="text-weight-medium q-mb-sm">{{ $t(`status.${status}`) }}</p>
        <p>{{ $t(`status.${status}.explanation`) }}</p>
        <p class="text-caption text-weight-medium q-mb-xs">{{ $t('status.next_label') }}</p>
        <p class="q-mb-none">{{ $t(`status.${status}.next`) }}</p>
      </div>
    </q-menu>
  </q-chip>
</template>
