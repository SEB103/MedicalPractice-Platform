<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { berlinDate, waitlistApi, type WaitlistEntryDto } from '../services/api'
import { formatDate } from '../services/appointments'
import { t } from '../i18n'

const entries = ref<WaitlistEntryDto[]>([])
const busyId = ref<number | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    entries.value = await waitlistApi.list()
  } catch {
    error.value = t('waitlist.load_failed')
  }
})

async function change(entry: WaitlistEntryDto, action: () => Promise<WaitlistEntryDto | void>) {
  busyId.value = entry.id
  error.value = ''
  try {
    const updated = await action()
    entries.value = entries.value.flatMap((e) => (e.id !== entry.id ? [e] : updated ? [updated] : []))
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.request_failed')
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <section v-if="entries.length || error" aria-labelledby="waitlist-title">
    <h2 id="waitlist-title" class="text-h6">{{ $t('waitlist.title') }}</h2>
    <q-banner v-if="error" rounded role="alert" class="q-mb-md">{{ error }}</q-banner>
    <q-card v-for="entry in entries" :key="entry.id" flat bordered class="q-mb-md" data-testid="waitlist-entry">
      <q-card-section>
        <div class="text-subtitle1">{{ entry.service.title }}</div>
        <div>
          {{ $t('waitlist.period', { from: formatDate(entry.date_from), to: formatDate(entry.date_to) }) }}
        </div>
        <p class="muted q-mt-sm">
          {{
            entry.notified_at
              ? $t('waitlist.notified', { date: formatDate(berlinDate(entry.notified_at)) })
              : $t('waitlist.waiting')
          }}
        </p>
        <div class="row q-gutter-sm">
          <template v-if="entry.notified_at">
            <q-btn
              color="primary"
              unelevated
              no-caps
              :to="{ path: '/patient/calendar', query: { service: String(entry.service.id) } }"
              :label="$t('waitlist.view_times')"
            />
            <q-btn
              outline
              no-caps
              color="primary"
              :label="$t('waitlist.wait_further')"
              :loading="busyId === entry.id"
              @click="change(entry, () => waitlistApi.waitFurther(entry.id))"
            />
          </template>
          <q-btn
            flat
            no-caps
            color="primary"
            :label="$t('waitlist.leave')"
            :aria-label="$t('waitlist.leave_label', { service: entry.service.title })"
            :disable="busyId === entry.id"
            @click="change(entry, () => waitlistApi.leave(entry.id))"
          />
        </div>
      </q-card-section>
    </q-card>
  </section>
</template>
