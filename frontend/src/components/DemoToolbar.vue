<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useQuasar } from 'quasar'
import { useDemoStore } from '../stores/demo'
import { themes, modes } from '../mocks/practice'
import type { Role } from '../types/domain'
import { t } from '../i18n'
const demo = useDemoStore()
const router = useRouter()
const $q = useQuasar()
const expanded = ref(false)
const roles = computed(() => [
  { label: t('demo.role.visitor'), value: 'visitor' },
  { label: t('demo.role.approved'), value: 'approved' },
  { label: t('demo.role.pending'), value: 'pending' },
])
const themeOptions = computed(() => themes.map((o) => ({ label: t(o.labelKey), value: o.value })))
const modeOptions = computed(() => modes.map((o) => ({ label: t(o.labelKey), value: o.value })))
function changeRole(role: Role) {
  demo.state.role = role
  void router.push(
    role === 'approved' ? '/patient/overview' : role === 'pending' ? '/freigabe' : '/',
  )
}
function reset() {
  $q.dialog({
    title: t('demo.reset.title'),
    message: t('demo.reset.message'),
    cancel: { label: t('common.action.cancel'), flat: true },
    ok: { label: t('demo.reset.ok'), color: 'primary' },
  }).onOk(() => {
    demo.reset()
    void router.push('/')
  })
}
</script>
<template>
  <div class="demo-bar">
    <div class="row items-center justify-between q-gutter-sm">
      <span class="text-caption text-weight-medium">
        {{ $t('demo.toolbar.title') }}
      </span>
      <q-btn
        flat
        dense
        size="sm"
        :icon="expanded ? 'expand_less' : 'tune'"
        :label="expanded ? $t('demo.toolbar.close') : $t('demo.toolbar.open')"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      />
    </div>
    <div v-if="expanded" class="row items-center q-gutter-sm q-pt-sm">
      <q-select
        v-model="demo.state.theme"
        class="demo-select"
        dense
        outlined
        emit-value
        map-options
        :options="themeOptions"
        :label="$t('demo.toolbar.profile')"
      />
      <q-select
        v-model="demo.state.mode"
        class="demo-select"
        dense
        outlined
        emit-value
        map-options
        :options="modeOptions"
        :label="$t('common.display.label')"
      />
      <q-select
        :model-value="demo.state.role"
        class="demo-select"
        dense
        outlined
        emit-value
        map-options
        :options="roles"
        :label="$t('demo.toolbar.role')"
        @update:model-value="changeRole"
      />
      <q-btn
        flat
        no-caps
        icon="event_busy"
        :label="demo.conflictNext ? $t('demo.toolbar.conflict_set') : $t('demo.toolbar.conflict_next')"
        @click="demo.conflictNext = !demo.conflictNext"
      />
      <q-btn flat dense icon="restart_alt" :label="$t('demo.toolbar.reset')" @click="reset" />
      <q-btn
        flat
        dense
        icon="wifi_off"
        :label="demo.failNext ? $t('demo.toolbar.failure_set') : $t('demo.toolbar.failure_next')"
        @click="demo.failNext = !demo.failNext"
      />
    </div>
    <div v-if="!demo.storageAvailable" role="status" class="text-caption">
      {{ $t('demo.toolbar.no_storage') }}
    </div>
  </div>
</template>
