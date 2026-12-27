<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi, roleFor } from '../../services/api'
import { ApiError, fieldErrors } from '../../services/http'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import ReminderConsent from '../../components/ReminderConsent.vue'
import { t } from '../../i18n'

const route = useRoute()
const router = useRouter()
const demo = useDemoStore()
const token = String(route.query.token ?? '')
const state = ref<'loading' | 'ready' | 'invalid' | 'exists'>('loading')
const email = ref('')
const password = ref('')
const agreed = ref(false)
const reminders = reactive({ reminders_consent: false, phone_reminders_consent: false })
const busy = ref(false)
const error = ref('')

function showProblem(e: unknown) {
  if (e instanceof ApiError && e.code === 'account_exists') state.value = 'exists'
  else if (e instanceof ApiError && e.code === 'invalid_token') state.value = 'invalid'
  else error.value = e instanceof Error ? e.message : t('errors.request_failed')
}

onMounted(async () => {
  if (!apiMode) {
    state.value = 'invalid'
    return
  }
  try {
    email.value = (await authApi.invitation(token)).email
    state.value = 'ready'
  } catch (e) {
    showProblem(e)
    if (state.value === 'loading') state.value = 'invalid'
  }
})

async function accept() {
  busy.value = true
  error.value = ''
  try {
    demo.me = await authApi.acceptInvitation(token, password.value, { ...reminders })
    demo.state.role = roleFor(demo.me)
    void router.push('/patient/overview')
  } catch (e) {
    const fields = fieldErrors(e)
    if (fields.password) error.value = fields.password
    else showProblem(e)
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
          :eyebrow="$t('auth.invite.eyebrow')"
          :title="$t('auth.invite.title')"
          :description="$t('auth.invite.description')"
        />
        <p v-if="state === 'loading'" role="status">{{ $t('common.loading.moment') }}</p>
        <q-form v-else-if="state === 'ready'" class="q-gutter-md" @submit="accept">
          <q-input outlined readonly :model-value="email" :label="$t('auth.field.email')" />
          <q-input
            v-model="password"
            outlined
            type="password"
            :label="$t('auth.field.password') + ' *'"
            autocomplete="new-password"
            :hint="$t('auth.password.hint')"
            :rules="[(v) => !!v || $t('auth.password.required')]"
          />
          <div>
            <q-checkbox v-model="agreed" :label="$t('auth.privacy.noticed') + ' *'" />
            <router-link to="/datenschutz" class="q-ml-sm">{{ $t('auth.privacy.read') }}</router-link>
          </div>
          <ReminderConsent v-model:email="reminders.reminders_consent" v-model:phone="reminders.phone_reminders_consent" />
          <q-banner v-if="error" rounded role="alert">{{ error }}</q-banner>
          <q-btn
            color="primary"
            unelevated
            no-caps
            type="submit"
            class="full-width"
            :label="$t('auth.invite.submit')"
            :loading="busy"
            :disable="!agreed"
          />
        </q-form>
        <template v-else-if="state === 'exists'">
          <q-banner rounded role="alert" class="q-mb-lg">
            {{ $t('auth.invite.exists') }}
          </q-banner>
          <q-btn color="primary" unelevated no-caps to="/anmelden" :label="$t('auth.to_login')" />
        </template>
        <template v-else>
          <q-banner rounded role="alert" class="q-mb-lg">
            {{ $t('auth.invite.invalid') }}
          </q-banner>
          <q-btn color="primary" unelevated no-caps to="/anmelden" :label="$t('auth.to_login')" />
        </template>
      </q-card-section>
    </q-card>
  </q-page>
</template>
