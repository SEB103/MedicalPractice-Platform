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
    loadError.value = e instanceof Error ? e.message : 'Termine konnten nicht geladen werden.'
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
    title: 'Termin absagen?',
    message:
      apiMode
        ? 'Der Termin wird abgesagt und die Zeit wieder freigegeben.'
        : 'Die Absage wird in Ihrer Demo-Terminübersicht gespeichert. Es wird keine Nachricht versendet.',
    cancel: { label: 'Termin behalten', flat: true },
    ok: { label: 'Termin absagen', color: 'negative' },
  }).onOk(async () => {
    busy.value = true
    error.value = ''
    try {
      await api.cancel(id)
      $q.notify({ type: 'positive', message: apiMode ? 'Termin abgesagt.' : 'Demo-Termin abgesagt.' })
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Absage fehlgeschlagen'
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
        label="Meine Termine"
        class="q-mb-lg"
      />
      <PageHeading title="Termindetails" />
      <q-card v-if="item" flat bordered>
        <q-card-section class="q-pa-lg">
          <div class="row justify-between items-center">
            <h2 class="text-h5 q-mb-none">{{ item.service }}</h2>
            <StatusChip :status="item.status" />
          </div>
          <p class="text-h4 q-mt-xl q-mb-sm">{{ formatDate(item.date) }}</p>
          <p class="text-h6">{{ item.time }} Uhr · {{ item.durationMinutes ?? 30 }} Minuten</p>
          <p class="muted">
            Dr. Anna Linden · Praxis Linden
            <br />
            {{ practiceContact.locationLabel }}
            <br />
            {{ practiceContact.address }}
          </p>
          <q-banner v-if="item.note" rounded class="q-my-lg" role="status">
            Hinweis der Praxis: {{ item.note }}
          </q-banner>
          <q-banner v-if="item.status === 'pending' && apiMode" rounded class="q-my-lg">
            Ihre Anfrage wartet auf Bestätigung durch die Praxis.
          </q-banner>
          <q-banner v-else-if="item.status === 'pending'" rounded class="q-my-lg">
            Ihre Anfrage wartet auf Bestätigung. Diese Demo enthält keine echte Praxisfreigabe für
            Termine.
          </q-banner>
          <q-btn
            v-if="apiMode && canAddToCalendar(item)"
            outline
            no-caps
            color="primary"
            icon="event"
            label="In Kalender eintragen"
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
              label="Termin verschieben"
              :disable="busy"
              :to="{ path: '/patient/calendar', query: { replace: item.id } }"
            />
            <q-btn
              outline
              color="negative"
              no-caps
              label="Termin absagen"
              :loading="busy"
              @click="cancel"
            />
          </div>
          <p v-else class="muted">Für diesen Termin sind keine Änderungen mehr möglich.</p>
          <q-banner v-if="error" role="alert" class="q-mt-lg">{{ error }}</q-banner>
        </q-card-section>
      </q-card>
      <FirstVisitCard v-if="showFirstVisit" class="q-mt-lg" />
      <p v-if="!item && loading" role="status">Termin wird geladen …</p>
      <q-banner v-else-if="!item && loadError" role="alert">{{ loadError }}</q-banner>
      <q-banner v-else-if="!item">
        Dieser Termin wurde nicht gefunden oder die Demo wurde zurückgesetzt.
      </q-banner>
    </div>
  </q-page>
</template>
