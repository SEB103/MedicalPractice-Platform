<script setup lang="ts">
import { ref } from 'vue'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import PageHeading from '../../components/PageHeading.vue'
import { t } from '../../i18n'
const sent = ref(false)
const email = ref('')
const busy = ref(false)
const error = ref('')
async function request() {
  if (!apiMode) {
    sent.value = true
    return
  }
  busy.value = true
  error.value = ''
  try {
    await authApi.requestPasswordReset(email.value.trim())
    sent.value = true
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.request_failed')
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <q-page class="page-space flex justify-center">
    <q-card flat bordered class="auth-card self-start">
      <q-card-section class="q-pa-lg">
        <PageHeading
          :title="$t('auth.login.forgot')"
          :description="apiMode ? $t('auth.forgot.description') : $t('auth.forgot.demo_description')"
        />
        <q-form class="q-gutter-md" @submit="request">
          <q-input
            v-if="apiMode"
            v-model="email"
            outlined
            type="email"
            :label="$t('auth.field.email')"
            autocomplete="email"
            :rules="[(v) => !!v || $t('auth.field.email_required')]"
          />
          <q-input
            v-else
            outlined
            readonly
            model-value="max.mustermann@example.invalid"
            :label="$t('auth.login.demo_email')"
          />
          <q-banner v-if="sent" rounded role="status">
            {{ apiMode ? $t('auth.forgot.sent') : $t('auth.forgot.demo_sent') }}
          </q-banner>
          <q-banner v-if="error" rounded role="alert">{{ error }}</q-banner>
          <q-btn
            color="primary"
            unelevated
            no-caps
            type="submit"
            :loading="busy"
            :label="apiMode ? $t('auth.forgot.submit') : $t('auth.forgot.demo_submit')"
          />
          <q-btn flat no-caps to="/anmelden" :label="$t('auth.back_to_login')" />
        </q-form>
      </q-card-section>
    </q-card>
  </q-page>
</template>
