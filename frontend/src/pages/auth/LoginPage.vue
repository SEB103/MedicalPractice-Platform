<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi, roleFor } from '../../services/api'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import { t } from '../../i18n'
const demo = useDemoStore()
const route = useRoute()
const router = useRouter()
const email = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
const registered = route.query.registered === '1'
function nextPath() {
  return typeof route.query.next === 'string' && route.query.next.startsWith('/patient/')
    ? route.query.next
    : '/patient/overview'
}
async function login() {
  if (!apiMode) {
    demo.state.role = 'approved'
    void router.push(nextPath())
    return
  }
  busy.value = true
  error.value = ''
  try {
    demo.me = await authApi.login(email.value.trim(), password.value)
    demo.state.role = roleFor(demo.me)
    void router.push(demo.state.role === 'approved' ? nextPath() : '/freigabe')
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('auth.login.failed')
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <q-page class="page-space flex justify-center">
    <q-card flat bordered class="auth-card self-start">
      <q-card-section class="q-pa-lg">
        <q-icon name="person_outline" size="40px" color="primary" class="q-mb-md" />
        <PageHeading
          :title="$t('auth.login.title')"
          :eyebrow="$t('layout.patient_area')"
          :description="$t('auth.login.description')"
        />
        <q-banner v-if="registered" rounded class="q-mb-lg" role="status">
          {{ $t('auth.login.registered') }}
        </q-banner>
        <q-form v-if="apiMode" class="q-gutter-md" @submit="login">
          <q-input
            v-model="email"
            outlined
            type="email"
            :label="$t('auth.field.email')"
            autocomplete="username"
            :rules="[(v) => !!v || $t('auth.field.email_required')]"
          />
          <q-input
            v-model="password"
            outlined
            type="password"
            :label="$t('auth.field.password')"
            autocomplete="current-password"
            :rules="[(v) => !!v || $t('auth.password.required')]"
          />
          <q-banner v-if="error" rounded role="alert">{{ error }}</q-banner>
          <q-btn
            color="primary"
            unelevated
            no-caps
            type="submit"
            class="full-width"
            :label="$t('auth.login.submit')"
            :loading="busy"
          />
        </q-form>
        <template v-else>
          <q-banner rounded class="q-mb-lg">
            {{ $t('auth.login.demo_notice') }}
          </q-banner>
          <q-input
            outlined
            readonly
            model-value="max.mustermann@example.invalid"
            :label="$t('auth.login.demo_email')"
            class="q-mb-md"
          />
          <q-input
            outlined
            readonly
            model-value="demo-password"
            type="password"
            :label="$t('auth.login.demo_password')"
            class="q-mb-lg"
          />
          <q-btn
            color="primary"
            unelevated
            no-caps
            class="full-width"
            :label="$t('auth.login.demo_submit')"
            @click="login"
          />
        </template>
        <q-btn
          flat
          no-caps
          to="/passwort-vergessen"
          :label="$t('auth.login.forgot')"
          class="full-width q-mt-sm"
        />
        <q-separator class="q-my-lg" />
        <p class="muted">{{ $t('auth.login.new_here') }}</p>
        <q-btn
          outline
          color="primary"
          no-caps
          :to="{ path: '/registrieren', query: { next: route.query.next } }"
          :label="apiMode ? $t('auth.login.register') : $t('auth.login.demo_register')"
          class="full-width"
        />
      </q-card-section>
    </q-card>
  </q-page>
</template>
