<script setup lang="ts">
import { computed, ref } from 'vue'
import type { QTableColumn } from 'quasar'
import PageHeading from '../../components/PageHeading.vue'
import StatusChip from '../../components/StatusChip.vue'
import LoadState from '../../components/LoadState.vue'
import WaitlistCard from '../../components/WaitlistCard.vue'
import { apiMode } from '../../config/api'
import { useClock } from '../../composables/useClock'
import { useAppointments } from '../../composables/useAppointments'
import { isUpcoming, formatDate } from '../../services/appointments'
import type { Appointment } from '../../types/domain'
import { t } from '../../i18n'
const { records, loading, error, load } = useAppointments()
const now = useClock()
const filter = ref('upcoming')
const rows = computed(() =>
  records.value
    .filter(
      (a) =>
        filter.value === 'all' ||
        (filter.value === 'upcoming'
          ? isUpcoming(a, now.value)
          : !isUpcoming(a, now.value)),
    )
    .sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time)),
)
function moveText(item: Appointment): string {
  const move = item.pendingMove
  return move ? t('appointments.move_requested', { date: formatDate(move.date), time: move.time }) : ''
}
const columns = computed<QTableColumn[]>(() => [
  { name: 'date', label: t('appointments.column.date'), field: 'date', align: 'left', sortable: true },
  { name: 'time', label: t('appointments.column.time'), field: 'time', align: 'left' },
  { name: 'service', label: t('appointments.column.service'), field: 'service', align: 'left' },
  { name: 'status', label: t('appointments.column.status'), field: 'status', align: 'left' },
  { name: 'action', label: '', field: 'id', align: 'right' },
])
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <div class="row justify-between items-start q-gutter-md">
        <PageHeading
          :title="$t('nav.patient.appointments')"
          :description="$t('appointments.description')"
        />
        <q-btn
          color="primary"
          unelevated
          no-caps
          icon="add"
          to="/patient/calendar"
          :label="$t('appointments.new')"
        />
      </div>
      <q-tabs v-model="filter" align="left" active-color="primary" no-caps class="q-mb-lg">
        <q-tab name="upcoming" :label="$t('appointments.tab.upcoming')" />
        <q-tab name="history" :label="$t('appointments.tab.history')" />
        <q-tab name="all" :label="$t('appointments.tab.all')" />
      </q-tabs>
      <LoadState :loading="loading" :error="error" @retry="load">
        <q-table
          flat
          bordered
          :rows="rows"
          :columns="columns"
          row-key="id"
          :grid="$q.screen.lt.md"
          :pagination="{ rowsPerPage: 10 }"
          :no-data-label="$t('appointments.empty')"
          :rows-per-page-label="$t('appointments.per_page')"
        >
          <template #no-data>
            <div class="full-width column items-center q-pa-lg q-gutter-md" data-testid="appointments-empty">
              <q-icon name="event_busy" size="40px" class="muted" />
              <span>{{ $t('appointments.empty') }}</span>
              <q-btn color="primary" no-caps to="/patient/calendar" :label="$t('dashboard.request')" />
            </div>
          </template>
          <template #body-cell-date="props">
            <q-td :props="props">{{ formatDate(props.row.date) }}</q-td>
          </template>
          <template #body-cell-status="props">
            <q-td :props="props">
              <StatusChip :status="props.row.status" />
              <div v-if="props.row.pendingMove" class="muted q-mt-xs">{{ moveText(props.row) }}</div>
            </q-td>
          </template>
          <template #body-cell-action="props">
            <q-td :props="props">
              <q-btn
                flat
                no-caps
                color="primary"
                :to="'/patient/details/' + props.row.id"
                :label="$t('appointments.details')"
                icon-right="chevron_right"
              />
            </q-td>
          </template>
          <template #item="props">
            <div class="col-12 q-pa-xs">
              <q-card flat bordered>
                <q-card-section>
                  <div class="row justify-between items-center">
                    <span class="text-subtitle1">{{ formatDate(props.row.date) }}</span>
                    <StatusChip :status="props.row.status" />
                  </div>
                  <p class="q-mt-sm">{{ $t('appointments.time_service', { time: props.row.time, service: props.row.service }) }}</p>
                  <p v-if="props.row.pendingMove" class="muted">{{ moveText(props.row) }}</p>
                  <q-btn
                    outline
                    no-caps
                    color="primary"
                    :to="'/patient/details/' + props.row.id"
                    :label="$t('appointments.details_view')"
                  />
                </q-card-section>
              </q-card>
            </div>
          </template>
        </q-table>
      </LoadState>
      <WaitlistCard v-if="apiMode" class="q-mt-xl" />
    </div>
  </q-page>
</template>
