<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { apiMode } from '../../config/api'
import { useRoute, useRouter } from 'vue-router'
import { useQuasar } from 'quasar'
import { useDemoStore } from '../../stores/demo'
import { usePatientService } from '../../services/patient-service'
import {
  berlinToday,
  firstAvailableDate,
  formatDate,
  slotsFor,
  canChange,
  keptOriginal,
} from '../../services/appointments'
import { scheduleFor, closureLabel, closureReason, timeLabel, minutes } from '../../services/schedule'
import { practiceContact } from '../../services/practice-config'
import { useClock } from '../../composables/useClock'
import PageHeading from '../../components/PageHeading.vue'
import StatusChip from '../../components/StatusChip.vue'
import WaitlistForm from '../../components/WaitlistForm.vue'
import { ApiError } from '../../services/http'
import { t } from '../../i18n'
const demo = useDemoStore()
const route = useRoute()
const router = useRouter()
const api = usePatientService()
const $q = useQuasar()
const now = useClock()
const today = computed(() => berlinToday(now.value))
const busy = ref(false)
const error = ref('')
const replaceId = computed(() =>
  demo.state.role === 'approved' && typeof route.query.replace === 'string'
    ? route.query.replace
    : undefined,
)
const original = computed(() => demo.state.appointments.find((a) => a.id === replaceId.value))
const invalidReplacement = computed(
  () => !!replaceId.value && (!original.value || !canChange(original.value, today.value)),
)
// A confirmed appointment stays until the practice decides, also when its open request is changed.
const keepsConfirmed = computed(
  () =>
    original.value?.status === 'confirmed' ||
    (!!original.value && !!keptOriginal(original.value, demo.state.appointments)),
)
const choices = computed(() => {
  const options = demo.practice.services.map((s) => ({
    label: s.title,
    value: s.id,
    duration: s.durationMinutes,
  }))
  if (
    original.value &&
    !options.some(
      (s) => s.value === original.value?.serviceId && s.label === original.value?.service,
    )
  )
    options.push({
      label: original.value.service,
      value: 'legacy:' + original.value.id,
      duration: original.value.durationMinutes ?? 30,
    })
  return options
})
const savedDraft =
  !route.query.replace &&
  !route.query.service &&
  demo.bookingDraft?.practiceProfile === demo.state.theme &&
  choices.value.some((s) => s.value === demo.bookingDraft?.serviceId)
    ? demo.bookingDraft
    : null
const step = ref(savedDraft?.step ?? 1)
const selectedServiceId = ref(
  original.value
    ? (choices.value.find(
        (s) => s.value === original.value?.serviceId && s.label === original.value?.service,
      )?.value ?? 'legacy:' + original.value.id)
    : (choices.value.find((s) => s.value === route.query.service)?.value ??
        savedDraft?.serviceId ??
        choices.value[0]?.value ??
        ''),
)
const selection = computed(() => choices.value.find((s) => s.value === selectedServiceId.value))
const service = computed(() => selection.value?.label ?? '')
const duration = computed(() => selection.value?.duration ?? 30)
const day = ref<string | null>(
  savedDraft?.day ?? firstAvailableDate(demo.state.appointments, duration.value),
)
const time = ref(savedDraft?.time ?? '')
const schedule = computed(() => scheduleFor(today.value))
const serverAvailable = computed(() => {
  const map = demo.availability[selectedServiceId.value] ?? {}
  return Object.fromEntries(
    Object.entries(map).map(([date, slots]) => [
      date,
      slots
        .map((s) => s.time)
        .filter((t) => !(original.value?.date === date && original.value.time === t)),
    ]),
  ) as Record<string, string[]>
})
const loadingSlots = ref(false)
async function refreshAvailability() {
  if (!apiMode || !selectedServiceId.value || selectedServiceId.value.startsWith('legacy:')) return
  loadingSlots.value = true
  try {
    await demo.loadAvailability(selectedServiceId.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('booking.errors.slots_load')
  } finally {
    loadingSlots.value = false
  }
}
watch(selectedServiceId, refreshAvailability, { immediate: true })
onMounted(() => {
  if (apiMode && demo.state.role === 'approved') void api.list().catch(() => undefined)
})
const closureNotice = computed(() =>
  (demo.schedule?.closures ?? []).map((c) => closureLabel(c, formatDate)).join('; '),
)
const localAvailable = computed(() =>
  Object.fromEntries(
    Array.from({ length: schedule.value.horizonDays }, (_, i) => {
      const d = new Date(today.value + 'T12:00:00Z')
      d.setUTCDate(d.getUTCDate() + i + 1)
      const date = d.toISOString().slice(0, 10)
      return [
        date,
        slotsFor(
          date,
          demo.state.appointments,
          today.value,
          duration.value,
          schedule.value,
          original.value?.status === 'confirmed' ? original.value.pendingMove?.id : replaceId.value,
        ).filter((t) => !(original.value?.date === date && original.value.time === t)),
      ]
    }),
  ),
)
const available = computed<Record<string, string[]>>(() =>
  apiMode ? serverAvailable.value : localAvailable.value,
)
const slots = computed(() => (day.value ? (available.value[day.value] ?? []) : []))
function dateAllowed(value: string) {
  return !!available.value[value.replaceAll('/', '-')]?.length
}
const dayMessage = computed(() =>
  day.value
    ? closureReason(day.value, schedule.value) || t('booking.day.no_slots')
    : t('booking.day.choose_available'),
)
watch(
  available,
  () => {
    if (!day.value || !dateAllowed(day.value))
      day.value = Object.keys(available.value).find((d) => available.value[d]!.length > 0) ?? null
    if (!slots.value.includes(time.value)) {
      time.value = ''
      if (step.value === 3) step.value = 2
    }
  },
  { immediate: true },
)
watch(service, () => {
  time.value = ''
})
const dayAppointments = computed(() =>
  demo.state.role === 'approved'
    ? demo.state.appointments.filter((a) => a.date === day.value && a.status !== 'cancelled')
    : [],
)
const events = computed(() =>
  demo.state.appointments
    .filter((a) => demo.state.role === 'approved' && a.status !== 'cancelled')
    .map((a) => a.date.replaceAll('-', '/')),
)
watch(day, () => {
  time.value = ''
  error.value = ''
})
watch(
  () => demo.state.theme,
  () => {
    selectedServiceId.value = choices.value[0]?.value ?? ''
    step.value = 1
    demo.bookingDraft = null
  },
)
const dayHeading = ref<HTMLElement | null>(null)
/** A day chosen at the end of the page: show its times. */
async function showDay(value: string) {
  day.value = value
  await nextTick()
  dayHeading.value?.scrollIntoView({ block: 'center' })
}
const nearestDates = computed(() =>
  Object.keys(available.value)
    .filter((d) => available.value[d]!.length > 0)
    .slice(0, 5),
)
watch([selectedServiceId, day, time, step], () => {
  if (!replaceId.value)
    demo.bookingDraft = {
      service: service.value,
      serviceId: selectedServiceId.value,
      practiceProfile: demo.state.theme,
      day: day.value,
      time: time.value,
      step: step.value,
    }
})
async function submit() {
  if (
    !day.value ||
    !slots.value.includes(time.value) ||
    !selection.value ||
    invalidReplacement.value
  )
    return
  busy.value = true
  error.value = ''
  const doneMessage = keepsConfirmed.value ? t('booking.done.move_requested') : t('booking.done.rescheduled')
  try {
    const result = await api.book(
      {
        date: day.value,
        time: time.value,
        service: service.value,
        serviceId: selectedServiceId.value.startsWith('legacy:')
          ? undefined
          : selectedServiceId.value,
        practiceProfile: demo.state.theme,
      },
      replaceId.value,
    )
    $q.notify({
      type: 'positive',
      message: replaceId.value
        ? doneMessage
        : apiMode
          ? t('booking.done.requested')
          : t('booking.done.demo_requested'),
    })
    demo.bookingDraft = null
    await router.push('/patient/details/' + result.id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.request_failed')
    await refreshAvailability()
    if (!slots.value.includes(time.value) || (e instanceof ApiError && e.code === 'slot_unavailable')) {
      time.value = ''
      step.value = 2
    }
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="replaceId ? $t('detail.reschedule') : $t('booking.title')"
        :description="$t('booking.description')"
      />
      <q-banner v-if="invalidReplacement" class="q-mb-lg" role="alert">
        {{ $t('booking.cannot_reschedule') }}
        <q-btn flat no-caps to="/patient/appointments" :label="$t('booking.to_overview')" />
      </q-banner>
      <template v-else>
        <q-banner v-if="original" rounded class="q-mb-lg">
          {{
            $t(original.status === 'confirmed' ? 'booking.previous_confirmed' : 'booking.previous', {
              date: formatDate(original.date),
              time: original.time,
            })
          }}
        </q-banner>
        <q-stepper
          v-model="step"
          flat
          bordered
          color="primary"
          :contracted="$q.screen.lt.sm"
          :vertical="$q.screen.lt.sm"
        >
          <q-step :name="1" :title="$t('appointments.column.service')" icon="medical_services" :done="step > 1">
            <h2 class="text-h6">{{ $t('booking.step1.question') }}</h2>
            <q-select
              v-model="selectedServiceId"
              outlined
              emit-value
              map-options
              :options="choices"
              :label="$t('appointments.column.service')"
            />
            <p class="muted q-mt-md">
              {{ $t('booking.step1.duration', { minutes: duration }) }}
            </p>
            <q-banner v-if="apiMode && closureNotice" rounded class="q-mt-md">
              {{ $t('booking.step1.closed', { closures: closureNotice }) }}
            </q-banner>
            <q-banner v-if="!apiMode" rounded class="q-mt-md">
              {{
                $t('booking.step1.demo_schedule', {
                  from: formatDate(schedule.absences[0]!.from),
                  to: formatDate(schedule.absences[0]!.to),
                  short: formatDate(Object.keys(schedule.overrides)[0]!),
                })
              }}
            </q-banner>
            <q-stepper-navigation>
              <q-btn
                color="primary"
                unelevated
                no-caps
                :label="$t('booking.step1.next')"
                :disable="!service"
                @click="step = 2"
              />
            </q-stepper-navigation>
          </q-step>
          <q-step :name="2" :title="$t('booking.step2.title')" icon="calendar_month" :done="step > 2">
            <h2 class="text-h6">{{ $t('booking.step2.nearest') }}</h2>
            <div class="row q-gutter-sm q-mb-lg" :aria-label="$t('booking.step2.nearest')">
              <q-btn
                v-for="date in nearestDates"
                :key="date"
                :outline="day !== date"
                :unelevated="day === date"
                color="primary"
                no-caps
                :label="formatDate(date)"
                :aria-pressed="day === date"
                @click="day = date"
              />
              <p v-if="!nearestDates.length" role="status">
                {{ $t('booking.step2.none') }}
              </p>
            </div>
            <div class="row q-col-gutter-xl">
              <div class="col-12 col-md-auto">
                <q-date
                  v-model="day"
                  class="booking-calendar"
                  mask="YYYY-MM-DD"
                  :events="events"
                  :options="dateAllowed"
                  event-color="orange"
                  :first-day-of-week="1"
                  minimal
                  flat
                  bordered
                />
                <p class="text-caption muted q-mt-sm">
                  {{ $t('booking.step2.legend_own') }}
                  <br />
                  {{ $t('booking.step2.legend_bookable') }}
                </p>
              </div>
              <div class="col-12 col-md">
                <h2 ref="dayHeading" class="text-h6">{{ day ? formatDate(day) : $t('booking.step2.choose_day') }}</h2>
                <div v-if="slots.length" class="slot-grid">
                  <q-btn
                    v-for="slot in slots"
                    :key="slot"
                    :outline="time !== slot"
                    :unelevated="time === slot"
                    color="primary"
                    :label="`${slot}–${timeLabel(minutes(slot) + duration)}`"
                    :aria-pressed="time === slot"
                    @click="time = slot"
                  />
                </div>
                <q-banner v-else rounded>
                  {{ dayMessage }} {{ $t('booking.step2.other_day') }}
                </q-banner>
                <div v-if="dayAppointments.length" class="q-mt-xl">
                  <h3 class="text-subtitle1">{{ $t('booking.step2.own_on_day') }}</h3>
                  <q-list bordered separator role="presentation">
                    <q-item
                      v-for="item in dayAppointments"
                      :key="item.id"
                      clickable
                      :to="'/patient/details/' + item.id"
                    >
                      <q-item-section>{{ $t('appointments.time_service', { time: item.time, service: item.service }) }}</q-item-section>
                      <q-item-section side><StatusChip :status="item.status" /></q-item-section>
                    </q-item>
                  </q-list>
                </div>
              </div>
            </div>
            <WaitlistForm
              v-if="apiMode && demo.state.role === 'approved' && !replaceId"
              :key="selectedServiceId"
              class="q-mt-xl"
              :service-id="selectedServiceId"
              :available="available"
              :today="today"
              :horizon-days="demo.schedule?.horizon_days ?? 90"
              :email-verified="demo.me?.email_verified ?? false"
              @choose="showDay"
            />
            <q-stepper-navigation class="q-gutter-sm">
              <q-btn
                color="primary"
                unelevated
                no-caps
                :label="$t('booking.step3.title')"
                :disable="!time || !day"
                @click="step = 3"
              />
              <q-btn flat no-caps :label="$t('common.action.back')" @click="step = 1" />
            </q-stepper-navigation>
          </q-step>
          <q-step :name="3" :title="$t('booking.step3.title')" icon="check">
            <h2 class="text-h6">{{ $t('booking.step3.summary') }}</h2>
            <q-list bordered separator>
              <q-item>
                <q-item-section>{{ $t('appointments.column.service') }}</q-item-section>
                <q-item-section>{{ service }}</q-item-section>
              </q-item>
              <q-item>
                <q-item-section>{{ $t('booking.step2.title') }}</q-item-section>
                <q-item-section>{{ $t('booking.step3.date_time', { date: day ? formatDate(day) : '', time }) }}</q-item-section>
              </q-item>
              <q-item>
                <q-item-section>{{ $t('booking.step3.patient') }}</q-item-section>
                <q-item-section>
                  {{ demo.state.role === 'approved' ? (apiMode ? demo.profile.name : $t('booking.step3.demo_patient')) : $t('booking.step3.after_login') }}
                </q-item-section>
              </q-item>
              <q-item>
                <q-item-section>{{ $t('booking.step3.place_duration') }}</q-item-section>
                <q-item-section>
                  {{ practiceContact.locationLabel }} · {{ $t('common.minutes', { minutes: duration }) }}
                  <br />
                  {{ practiceContact.address }}
                </q-item-section>
              </q-item>
            </q-list>
            <p v-if="apiMode" class="muted q-mt-lg">
              {{ $t('booking.step3.note') }}
            </p>
            <p v-else class="muted q-mt-lg">
              {{ $t('booking.step3.demo_note') }}
            </p>
            <q-stepper-navigation class="q-gutter-sm">
              <q-btn
                color="primary"
                unelevated
                no-caps
                v-if="demo.state.role === 'approved'"
                :label="replaceId ? $t('booking.submit.reschedule') : apiMode ? $t('dashboard.request') : $t('booking.submit.demo')"
                :loading="busy"
                :disable="!selection || !day || !slots.includes(time)"
                @click="submit"
              />
              <q-btn
                v-else
                color="primary"
                unelevated
                no-caps
                :to="
                  demo.state.role === 'pending' ? '/freigabe' : '/anmelden?next=/patient/calendar'
                "
                :label="demo.state.role === 'pending' ? $t('demo.role.pending') : $t('booking.submit.login')"
              />
              <q-btn flat no-caps :label="$t('common.action.back')" :disable="busy" @click="step = 2" />
            </q-stepper-navigation>
          </q-step>
        </q-stepper>
        <q-banner v-if="error" rounded role="alert" class="q-mt-lg">
          <template #avatar><q-icon name="error_outline" color="negative" /></template>
          {{ error }}
        </q-banner>
        <q-btn
          v-if="replaceId"
          flat
          no-caps
          :disable="busy"
          :to="'/patient/details/' + replaceId"
          :label="$t('booking.cancel_reschedule')"
          class="q-mt-md"
        />
      </template>
    </div>
  </q-page>
</template>
