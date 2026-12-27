<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi, type RegistrationInput } from '../../services/api'
import { fieldErrors } from '../../services/http'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import ReminderConsent from '../../components/ReminderConsent.vue'
import { t } from '../../i18n'
const agreed = ref(false)
const demo = useDemoStore()
const router = useRouter()
const route = useRoute()
const busy = ref(false)
const error = ref('')
const errors = ref<Record<string, string>>({})
const form = reactive<Omit<RegistrationInput, 'privacy_accepted'>>({
  first_name: '',
  last_name: '',
  birth_date: '',
  email: '',
  phone: '',
  street: '',
  postal_code: '',
  city: '',
  password: '',
  reminders_consent: false,
  phone_reminders_consent: false,
})
const required = (v: string) => !!v || t('common.field.required')
async function register() {
  if (!agreed.value) return
  if (!apiMode) {
    demo.state.role = 'pending'
    void router.push({ path: '/freigabe', query: { next: route.query.next } })
    return
  }
  busy.value = true
  error.value = ''
  errors.value = {}
  try {
    await authApi.register({ ...form, email: form.email.trim(), privacy_accepted: true })
    void router.push({ path: '/anmelden', query: { registered: '1', next: route.query.next } })
  } catch (e) {
    errors.value = fieldErrors(e)
    error.value = e instanceof Error ? e.message : t('auth.register.failed')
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
          :title="$t('auth.register.title')"
          :eyebrow="$t('auth.register.eyebrow')"
          :description="apiMode ? $t('auth.register.description') : $t('auth.register.demo_description')"
        />
        <q-form v-if="apiMode" class="q-gutter-y-md" @submit="register">
          <div>
            <div class="row q-col-gutter-md">
              <q-input v-model="form.first_name" class="col-12 col-sm-6" outlined :label="$t('auth.field.first_name') + ' *'"
                autocomplete="given-name" :rules="[required]" :error="!!errors.first_name" :error-message="errors.first_name" />
              <q-input v-model="form.last_name" class="col-12 col-sm-6" outlined :label="$t('auth.field.last_name') + ' *'"
                autocomplete="family-name" :rules="[required]" :error="!!errors.last_name" :error-message="errors.last_name" />
            </div>
          </div>
          <q-input v-model="form.birth_date" outlined type="date" :label="$t('auth.field.birth_date') + ' *'" stack-label
            autocomplete="bday" :rules="[required]" :error="!!errors.birth_date" :error-message="errors.birth_date" />
          <q-input v-model="form.email" outlined type="email" :label="$t('auth.field.email') + ' *'" autocomplete="email"
            :rules="[required]" :error="!!errors.email" :error-message="errors.email" />
          <q-input v-model="form.phone" outlined type="tel" :label="$t('auth.field.phone_optional')" autocomplete="tel"
            :error="!!errors.phone" :error-message="errors.phone" />
          <q-input v-model="form.street" outlined :label="$t('auth.field.street_optional')" autocomplete="street-address" />
          <div>
            <div class="row q-col-gutter-md">
              <q-input v-model="form.postal_code" class="col-4" outlined :label="$t('auth.field.postal_code')" autocomplete="postal-code" />
              <q-input v-model="form.city" class="col-8" outlined :label="$t('auth.field.city')" autocomplete="address-level2" />
            </div>
          </div>
          <q-input v-model="form.password" outlined type="password" :label="$t('auth.field.password') + ' *'" autocomplete="new-password"
            :hint="$t('auth.password.hint')"
            :rules="[required]" :error="!!errors.password" :error-message="errors.password" />
          <div>
            <q-checkbox v-model="agreed" :label="$t('auth.privacy.noticed') + ' *'" />
            <router-link to="/datenschutz" class="q-ml-sm">{{ $t('auth.privacy.read') }}</router-link>
          </div>
          <ReminderConsent v-model:email="form.reminders_consent" v-model:phone="form.phone_reminders_consent" />
          <q-banner v-if="error" rounded role="alert">{{ error }}</q-banner>
          <q-btn color="primary" unelevated no-caps type="submit" class="full-width"
            :label="$t('auth.register.submit')" :loading="busy" :disable="!agreed" />
          <q-btn flat no-caps to="/anmelden" :label="$t('auth.register.to_login')" class="full-width" />
        </q-form>
        <template v-else>
          <q-banner rounded class="q-mb-lg">
            {{ $t('auth.register.demo_notice') }}
          </q-banner>
          <q-form class="q-gutter-md" @submit="register">
            <q-input outlined readonly model-value="Max Mustermann" :label="$t('auth.register.demo_name')" />
            <q-input
              outlined
              readonly
              model-value="max.mustermann@example.invalid"
              :label="$t('auth.register.demo_email')"
            />
            <q-input
              outlined
              readonly
              type="password"
              model-value="demo-password"
              :label="$t('auth.register.demo_password')"
            />
            <q-checkbox
              v-model="agreed"
              :label="$t('auth.register.demo_agree')"
            />
            <q-btn
              color="primary"
              unelevated
              no-caps
              type="submit"
              class="full-width"
              :label="$t('auth.register.demo_submit')"
              :disable="!agreed"
            />
            <q-btn
              flat
              no-caps
              to="/anmelden"
              :label="$t('auth.register.to_login')"
              class="full-width"
            />
          </q-form>
        </template>
      </q-card-section>
    </q-card>
  </q-page>
</template>
