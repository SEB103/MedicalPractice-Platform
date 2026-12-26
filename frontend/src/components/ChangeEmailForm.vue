<script setup lang="ts">
import { ref } from 'vue'
import { authApi } from '../services/api'
import { fieldErrors } from '../services/http'
import { t } from '../i18n'

defineProps<{ openLabel: string }>()

const open = ref(false)
const email = ref('')
const password = ref('')
const sending = ref(false)
const sentTo = ref('')
const errors = ref<Record<string, string>>({})

function start() {
  sentTo.value = ''
  open.value = true
}

async function submit() {
  sending.value = true
  errors.value = {}
  try {
    await authApi.changeEmail(email.value.trim(), password.value)
    sentTo.value = email.value.trim()
    email.value = ''
    password.value = ''
    open.value = false
  } catch (e) {
    const fields = fieldErrors(e)
    errors.value = Object.keys(fields).length
      ? fields
      : { form: e instanceof Error ? e.message : t('errors.request_failed') }
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div>
    <q-banner v-if="sentTo" rounded class="q-mb-md" role="status">
      {{ $t('account.email.sent', { email: sentTo }) }} {{ $t('account.email.changed_hint') }}
    </q-banner>
    <q-btn v-if="!open" outline no-caps color="primary" :label="openLabel" @click="start" />
    <h3 v-if="open" class="text-subtitle1 q-mt-lg q-mb-sm">{{ $t('account.email.title') }}</h3>
    <q-form v-if="open" class="q-gutter-md" @submit="submit">
      <q-input
        v-model="email"
        outlined
        type="email"
        :label="$t('account.email.new')"
        autocomplete="email"
        :hint="$t('account.email.changed_hint')"
        :error="!!errors.new_email"
        :error-message="errors.new_email"
        :rules="[(v) => !!v || $t('auth.field.email_required')]"
      />
      <q-input
        v-model="password"
        outlined
        type="password"
        :label="$t('account.email.password')"
        autocomplete="current-password"
        :error="!!errors.password"
        :error-message="errors.password"
        :rules="[(v) => !!v || $t('auth.password.required')]"
      />
      <q-banner v-if="errors.form" rounded role="alert">{{ errors.form }}</q-banner>
      <div class="row q-gutter-sm">
        <q-btn color="primary" unelevated no-caps type="submit" :label="$t('account.email.submit')" :loading="sending" />
        <q-btn flat no-caps :label="$t('common.action.cancel')" @click="open = false" />
      </div>
    </q-form>
  </div>
</template>
