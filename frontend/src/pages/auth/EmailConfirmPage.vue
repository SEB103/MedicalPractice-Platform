<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'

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
    await authApi.verifyEmail(String(route.query.uid ?? ''), String(route.query.token ?? ''))
    state.value = 'done'
    await demo.refreshMe().catch(() => undefined)
  } catch (e) {
    state.value = 'invalid'
    error.value = e instanceof Error ? e.message : 'Der Link ist ungültig oder abgelaufen.'
  }
})
</script>

<template>
  <q-page class="page-space flex justify-center">
    <q-card flat bordered class="auth-card self-start">
      <q-card-section class="q-pa-lg">
        <PageHeading title="E-Mail-Adresse bestätigen" />
        <p v-if="state === 'working'" role="status">Einen Moment bitte …</p>
        <template v-else-if="state === 'done'">
          <q-banner rounded role="status" class="q-mb-lg">
            Vielen Dank, Ihre E-Mail-Adresse ist bestätigt. Wir informieren Sie jetzt per E-Mail
            über Ihre Registrierung und Ihre Termine.
          </q-banner>
          <q-btn v-if="demo.me" color="primary" unelevated no-caps to="/freigabe" label="Weiter" />
          <q-btn v-else color="primary" unelevated no-caps to="/anmelden" label="Zum Login" />
        </template>
        <template v-else>
          <q-banner rounded role="alert" class="q-mb-lg">
            {{ error }} Melden Sie sich an, um einen neuen Link anzufordern — oder Ihre Adresse ist
            bereits bestätigt.
          </q-banner>
          <q-btn color="primary" unelevated no-caps to="/anmelden" label="Zum Login" />
        </template>
      </q-card-section>
    </q-card>
  </q-page>
</template>
