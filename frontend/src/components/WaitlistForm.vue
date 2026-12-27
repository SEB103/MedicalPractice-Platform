<script setup lang="ts">
import { computed, ref } from 'vue'
import { waitlistApi } from '../services/api'
import { formatDate } from '../services/appointments'
import { fieldErrors } from '../services/http'
import { t } from '../i18n'

const props = defineProps<{
  serviceId: string
  /** Free times by day (YYYY-MM-DD) of this appointment type. */
  available: Record<string, string[]>
  today: string
  horizonDays: number
  /** Without a confirmed address the patient gets no e-mails. */
  emailVerified: boolean
}>()
const emit = defineEmits<{ choose: [day: string] }>()

function daysAhead(days: number): string {
  const date = new Date(props.today + 'T12:00:00Z')
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

const open = ref(false)
const done = ref(false)
const sending = ref(false)
const error = ref('')
const from = ref(daysAhead(1))
const to = ref(daysAhead(props.horizonDays))

const freeDays = computed(() =>
  Object.keys(props.available)
    .filter((day) => props.available[day]!.length > 0 && day >= from.value && day <= to.value)
    .sort()
    .slice(0, 5),
)

async function submit() {
  sending.value = true
  error.value = ''
  try {
    await waitlistApi.join(props.serviceId, from.value, to.value)
    done.value = true
    open.value = false
  } catch (e) {
    error.value =
      Object.values(fieldErrors(e))[0] ?? (e instanceof Error ? e.message : t('errors.request_failed'))
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div>
    <q-banner v-if="done" rounded role="status">
      {{ $t('waitlist.done') }}
      <template #action>
        <q-btn flat no-caps color="primary" to="/patient/appointments" :label="$t('booking.to_overview')" />
      </template>
    </q-banner>
    <q-btn
      v-else-if="!open"
      flat
      no-caps
      color="primary"
      icon="notifications_none"
      :label="$t('waitlist.open')"
      @click="open = true"
    />
    <q-card v-else flat bordered>
      <q-card-section>
        <h3 class="text-subtitle1 q-mt-none q-mb-sm">{{ $t('waitlist.title') }}</h3>
        <p>{{ $t('waitlist.intro') }}</p>
        <q-banner v-if="!emailVerified" rounded class="q-mb-md" data-testid="waitlist-unconfirmed">
          {{ $t('waitlist.unconfirmed') }}
          <template #action>
            <q-btn flat no-caps color="primary" to="/patient/settings" :label="$t('nav.patient.settings')" />
          </template>
        </q-banner>
        <q-form @submit="submit">
          <div class="row q-col-gutter-md">
            <q-input
              v-model="from"
              class="col-12 col-sm-6"
              outlined
              stack-label
              type="date"
              :min="daysAhead(1)"
              :label="$t('waitlist.from')"
            />
            <q-input
              v-model="to"
              class="col-12 col-sm-6"
              outlined
              stack-label
              type="date"
              :min="from"
              :label="$t('waitlist.until')"
            />
          </div>
          <div v-if="freeDays.length" class="q-mt-md" data-testid="waitlist-free">
            <p class="q-mb-sm">{{ $t('waitlist.already_free') }}</p>
            <div class="row q-gutter-sm">
              <q-btn
                v-for="day in freeDays"
                :key="day"
                outline
                no-caps
                color="primary"
                :label="formatDate(day)"
                :aria-label="$t('waitlist.choose_day', { date: formatDate(day) })"
                @click="emit('choose', day)"
              />
            </div>
            <p class="muted q-mt-md q-mb-none">{{ $t('waitlist.known_hint') }}</p>
          </div>
          <q-banner v-if="error" rounded role="alert" class="q-mt-md">{{ error }}</q-banner>
          <div class="row q-gutter-sm q-mt-sm">
            <q-btn
              color="primary"
              :outline="freeDays.length > 0"
              :unelevated="!freeDays.length"
              no-caps
              type="submit"
              :label="$t(freeDays.length ? 'waitlist.join_anyway' : 'waitlist.join')"
              :disable="!from || !to"
              :loading="sending"
            />
            <q-btn flat no-caps :label="$t('common.action.cancel')" @click="open = false" />
          </div>
        </q-form>
      </q-card-section>
    </q-card>
  </div>
</template>
