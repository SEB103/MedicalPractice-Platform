<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import PageHeading from '../../components/PageHeading.vue'
import StatusChip from '../../components/StatusChip.vue'
import LoadState from '../../components/LoadState.vue'
import FirstVisitCard from '../../components/FirstVisitCard.vue'
import GettingStartedCard from '../../components/GettingStartedCard.vue'
import { apiMode } from '../../config/api'
import { useClock } from '../../composables/useClock'
import { useDemoStore } from '../../stores/demo'
import { useAppointments } from '../../composables/useAppointments'
import { berlinToday, isUpcoming, formatDate } from '../../services/appointments'
import { t } from '../../i18n'
const { records, loading, error, load } = useAppointments()
const now = useClock()
const demo = useDemoStore()
const greeting = computed(() => t('dashboard.greeting', { name: demo.profile.name.split(' ')[0] ?? '' }))
const upcoming = computed(() =>
  records.value
    .filter((a) => isUpcoming(a, now.value))
    .sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time)),
)
const next = computed(() => upcoming.value[0])
// New website patients (or the demo) see the first-visit hint and the blank questionnaire.
const showFirstVisit = computed(() => !apiMode || demo.me?.patient?.first_visit === true)
const calendarDay = ref(berlinToday())
watch(
  next,
  (item) => {
    if (item) calendarDay.value = item.date
  },
  { immediate: true },
)
const calendarEvents = computed(() => upcoming.value.map((a) => a.date.replaceAll('-', '/')))
const selectedAppointments = computed(() =>
  upcoming.value.filter((a) => a.date === calendarDay.value),
)
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="greeting"
        :eyebrow="$t('nav.patient.overview')"
        :description="$t('dashboard.description')"
      />
      <FirstVisitCard v-if="showFirstVisit" class="q-mb-lg" />
      <LoadState :loading="loading" :error="error" @retry="load">
        <GettingStartedCard :has-appointments="records.length > 0" class="q-mb-lg" />
        <div class="row q-col-gutter-lg">
          <div class="col-12 col-lg-8">
            <q-card flat bordered class="q-pa-lg">
              <div class="row items-center justify-between">
                <h2 class="text-h6 q-mb-none">
                  {{ next?.status === 'pending' ? $t('dashboard.next_request') : $t('dashboard.next_confirmed') }}
                </h2>
                <q-icon name="event_available" color="primary" size="32px" />
              </div>
              <template v-if="next">
                <p class="text-h4 q-mt-xl q-mb-sm">{{ formatDate(next.date) }}</p>
                <p class="text-h6">
                  {{ $t('detail.time_duration', { time: next.time, minutes: next.durationMinutes ?? 30 }) }}
                </p>
                <p class="muted">{{ $t('dashboard.service_with_doctor', { service: next.service }) }}</p>
                <StatusChip :status="next.status" />
                <q-separator class="q-my-lg" />
                <q-btn
                  outline
                  color="primary"
                  no-caps
                  :to="'/patient/details/' + next.id"
                  :label="$t('dashboard.view_details')"
                  icon-right="arrow_forward"
                />
              </template>
              <template v-else>
                <q-icon name="event_busy" size="48px" class="q-my-lg muted" />
                <p>{{ $t('dashboard.none') }}</p>
                <q-btn color="primary" no-caps to="/patient/calendar" :label="$t('dashboard.request')" />
              </template>
            </q-card>
          </div>
          <div class="col-12 col-lg-4">
            <q-card flat class="hero-panel q-pa-lg full-height">
              <q-icon name="add_circle_outline" color="primary" size="40px" />
              <h2 class="text-h5 q-mt-lg">{{ $t('dashboard.next_step.title') }}</h2>
              <p class="muted">
                {{ $t('dashboard.next_step.text') }}
              </p>
              <q-btn
                color="primary"
                unelevated
                no-caps
                to="/patient/calendar"
                :label="$t('common.action.book')"
              />
            </q-card>
          </div>
          <div class="col-12">
            <q-card flat bordered>
              <q-card-section>
                <div class="row q-col-gutter-lg">
                  <div class="col-12 col-md-5 dashboard-calendar">
                    <h2 class="text-h6">{{ $t('dashboard.calendar.title') }}</h2>
                    <q-date
                      v-model="calendarDay"
                      mask="YYYY-MM-DD"
                      :events="calendarEvents"
                      event-color="primary"
                      minimal
                      flat
                      :first-day-of-week="1"
                    />
                    <p class="text-caption muted">
                      {{ $t('dashboard.calendar.legend') }}
                    </p>
                  </div>
                  <div class="col-12 col-md-7">
                    <h2 class="text-h6">
                      {{ calendarDay ? formatDate(calendarDay) : $t('dashboard.calendar.choose_day') }}
                    </h2>
                    <q-list v-if="selectedAppointments.length" separator>
                      <q-item
                        v-for="item in selectedAppointments"
                        :key="item.id"
                        clickable
                        :to="'/patient/details/' + item.id"
                      >
                        <q-item-section>
                          <q-item-label>{{ $t('appointments.time_service', { time: item.time, service: item.service }) }}</q-item-label>
                          <q-item-label caption>
                            {{ $t('dashboard.calendar.duration_doctor', { minutes: item.durationMinutes ?? 30 }) }}
                          </q-item-label>
                        </q-item-section>
                        <q-item-section side><StatusChip :status="item.status" /></q-item-section>
                      </q-item>
                    </q-list>
                    <p v-else class="muted">
                      {{ $t('dashboard.calendar.none') }}
                    </p>
                    <q-separator class="q-my-lg" />
                    <h3 class="text-subtitle1 text-weight-medium">{{ $t('dashboard.before.title') }}</h3>
                    <p class="muted">
                      {{ $t('dashboard.before.text') }}
                    </p>
                    <q-btn
                      flat
                      no-caps
                      color="primary"
                      to="/patienteninformationen"
                      :label="$t('dashboard.before.link')"
                      icon-right="arrow_forward"
                    />
                  </div>
                </div>
              </q-card-section>
            </q-card>
          </div>
          <div class="col-12 col-sm-6">
            <q-card flat bordered>
              <q-card-section>
                <h2 class="text-h6">{{ $t('nav.patient.appointments') }}</h2>
                <p class="muted">{{ $tn('dashboard.upcoming_count', upcoming.length) }}</p>
                <q-btn
                  flat
                  no-caps
                  color="primary"
                  to="/patient/appointments"
                  :label="$t('dashboard.open_overview')"
                  icon-right="arrow_forward"
                />
              </q-card-section>
            </q-card>
          </div>
          <div class="col-12 col-sm-6">
            <q-card flat bordered>
              <q-card-section>
                <h2 class="text-h6">{{ $t('nav.patient.profile') }}</h2>
                <p class="muted">{{ $t('dashboard.profile_text') }}</p>
                <q-btn
                  flat
                  no-caps
                  color="primary"
                  to="/patient/profile"
                  :label="$t('dashboard.view_profile')"
                  icon-right="arrow_forward"
                />
              </q-card-section>
            </q-card>
          </div>
        </div>
      </LoadState>
    </div>
  </q-page>
</template>
