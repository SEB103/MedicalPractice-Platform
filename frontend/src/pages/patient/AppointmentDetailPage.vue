<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useQuasar } from 'quasar'
import { practiceContact } from '../../services/practice-config'
import { useDemoStore } from '../../stores/demo'
import { usePatientService } from '../../services/patient-service'
import { canAddToCalendar, canChange, formatDate } from '../../services/appointments'
import { appointmentsApi } from '../../services/api'
import { apiMode } from '../../config/api'
import PageHeading from '../../components/PageHeading.vue'
import StatusChip from '../../components/StatusChip.vue'
import FirstVisitCard from '../../components/FirstVisitCard.vue'
import { t } from '../../i18n'
const demo = useDemoStore()
const route = useRoute()
const $q = useQuasar()
const api = usePatientService()
const busy = ref(false)
const error = ref('')
const item = computed(() => demo.state.appointments.find((a) => a.id === route.params.id))
// Appointments are not kept in the browser in API mode: load them when the page is opened
// directly (link from an e-mail, reload) instead of reporting the appointment as missing.
const loading = ref(apiMode)
const loadError = ref('')
onMounted(async () => {
  if (!apiMode) return
  try {
    await api.list()
  } catch (e) {
    loadError.value = e instanceof Error ? e.message : t('errors.appointments_load')
  } finally {
    loading.value = false
  }
})
const showFirstVisit = computed(
  () =>
    (!apiMode || demo.me?.patient?.first_visit === true) &&
    !!item.value &&
    ['pending', 'confirmed'].includes(item.value.status),
)
function cancel() {
  if (!item.value) return
  const id = item.value.id
  $q.dialog({
    title: t('detail.cancel.title'),
    message: apiMode ? t('detail.cancel.message') : t('detail.cancel.demo_message'),
    cancel: { label: t('detail.cancel.keep'), flat: true },
    ok: { label: t('detail.cancel.ok'), color: 'negative' },
  }).onOk(async () => {
    busy.value = true
    error.value = ''
    try {
      await api.cancel(id)
      $q.notify({ type: 'positive', message: apiMode ? t('detail.cancel.done') : t('detail.cancel.demo_done') })
    } catch (e) {
      error.value = e instanceof Error ? e.message : t('detail.cancel.failed')
    } finally {
      busy.value = false
    }
  })
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <q-btn
        flat
        no-caps
        to="/patient/appointments"
        icon="arrow_back"
        :label="$t('nav.patient.appointments')"
        class="q-mb-lg"
      />
      <PageHeading :title="$t('detail.title')" />
      <q-card v-if="item" flat bordered>
        <q-card-section class="q-pa-lg">
          <div class="row justify-between items-center">
            <h2 class="text-h5 q-mb-none">{{ item.service }}</h2>
            <StatusChip :status="item.status" />
          </div>
          <p class="text-h4 q-mt-xl q-mb-sm">{{ formatDate(item.date) }}</p>
          <p class="text-h6">{{ $t('detail.time_duration', { time: item.time, minutes: item.durationMinutes ?? 30 }) }}</p>
          <p class="muted">
            {{ $t('detail.doctor_practice') }}
            <br />
            {{ practiceContact.locationLabel }}
            <br />
            {{ practiceContact.address }}
          </p>
          <q-banner v-if="item.note" rounded class="q-my-lg" role="status">
            {{ $t('detail.note', { note: item.note }) }}
          </q-banner>
          <q-banner v-if="item.status === 'pending' && apiMode" rounded class="q-my-lg">
            {{ $t('detail.pending') }}
          </q-banner>
          <q-banner v-else-if="item.status === 'pending'" rounded class="q-my-lg">
            {{ $t('detail.demo_pending') }}
          </q-banner>
          <q-btn
            v-if="apiMode && canAddToCalendar(item)"
            outline
            no-caps
            color="primary"
            icon="event"
            :label="$t('detail.add_to_calendar')"
            :href="appointmentsApi.calendarUrl(item.id)"
            download="termin.ics"
            class="q-mt-md"
          />
          <q-separator class="q-my-lg" />
          <div v-if="canChange(item)" class="row q-gutter-sm">
            <q-btn
              color="primary"
              unelevated
              no-caps
              :label="$t('detail.reschedule')"
              :disable="busy"
              :to="{ path: '/patient/calendar', query: { replace: item.id } }"
            />
            <q-btn
              outline
              color="negative"
              no-caps
              :label="$t('detail.cancel.ok')"
              :loading="busy"
              @click="cancel"
            />
          </div>
          <p v-else class="muted">{{ $t('detail.no_changes') }}</p>
          <q-banner v-if="error" role="alert" class="q-mt-lg">{{ error }}</q-banner>
        </q-card-section>
      </q-card>
      <FirstVisitCard v-if="showFirstVisit" class="q-mt-lg" />
      <p v-if="!item && loading" role="status">{{ $t('detail.loading') }}</p>
      <q-banner v-else-if="!item && loadError" role="alert">{{ loadError }}</q-banner>
      <q-banner v-else-if="!item">
        {{ $t('detail.not_found') }}
      </q-banner>
    </div>
  </q-page>
</template>
