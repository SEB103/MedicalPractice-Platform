<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import { t } from '../../i18n'

/** Two links end here: the address given at registration, or (`change`) a new address for the account. */
const props = defineProps<{ change?: boolean }>()
const texts = props.change ? 'auth.change_email' : 'auth.confirm'
const route = useRoute()
const demo = useDemoStore()
const state = ref<'working' | 'done' | 'invalid'>('working')
const error = ref('')

onMounted(async () => {
  if (!apiMode) {
    state.value = 'done'
    return
  }
  try {
    const token = String(route.query.token ?? '')
    if (props.change) await authApi.confirmEmailChange(token)
    else await authApi.verifyEmail(String(route.query.uid ?? ''), token)
    state.value = 'done'
    await demo.refreshMe().catch(() => undefined)
  } catch (e) {
    state.value = 'invalid'
    error.value = e instanceof Error ? e.message : t('auth.confirm.invalid')
  }
})
</script>

<template>
  <q-page class="page-space flex justify-center">
    <q-card flat bordered class="auth-card self-start">
      <q-card-section class="q-pa-lg">
        <PageHeading :title="$t('auth.confirm.title')" />
        <p v-if="state === 'working'" role="status">{{ $t('common.loading.moment') }}</p>
        <template v-else-if="state === 'done'">
          <q-banner rounded role="status" class="q-mb-lg">
            {{ $t(`${texts}.done`) }}
          </q-banner>
          <q-btn v-if="demo.me" color="primary" unelevated no-caps to="/freigabe" :label="$t('common.action.continue')" />
          <q-btn v-else color="primary" unelevated no-caps to="/anmelden" :label="$t('auth.to_login')" />
        </template>
        <template v-else>
          <q-banner rounded role="alert" class="q-mb-lg">
            {{ error }} {{ $t(`${texts}.invalid_hint`) }}
          </q-banner>
          <q-btn color="primary" unelevated no-caps to="/anmelden" :label="$t('auth.to_login')" />
        </template>
      </q-card-section>
    </q-card>
  </q-page>
</template>
