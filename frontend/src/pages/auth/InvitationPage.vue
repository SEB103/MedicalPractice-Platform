<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi, roleFor } from '../../services/api'
import { ApiError, fieldErrors } from '../../services/http'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'

const route = useRoute()
const router = useRouter()
const demo = useDemoStore()
const token = String(route.query.token ?? '')
const state = ref<'loading' | 'ready' | 'invalid' | 'exists'>('loading')
const email = ref('')
const password = ref('')
const agreed = ref(false)
const busy = ref(false)
const error = ref('')

function showProblem(e: unknown) {
  if (e instanceof ApiError && e.code === 'account_exists') state.value = 'exists'
  else if (e instanceof ApiError && e.code === 'invalid_token') state.value = 'invalid'
  else error.value = e instanceof Error ? e.message : 'Die Anfrage ist fehlgeschlagen.'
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
    demo.me = await authApi.acceptInvitation(token, password.value)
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
          eyebrow="Einladung"
          title="Willkommen in Ihrem Patientenkonto."
          description="Legen Sie ein Passwort fest. Danach sehen Sie Ihre Termine und können neue anfragen."
        />
        <p v-if="state === 'loading'" role="status">Einen Moment bitte …</p>
        <q-form v-else-if="state === 'ready'" class="q-gutter-md" @submit="accept">
          <q-input outlined readonly :model-value="email" label="E-Mail-Adresse" />
          <q-input
            v-model="password"
            outlined
            type="password"
            label="Passwort *"
            autocomplete="new-password"
            hint="Mindestens 8 Zeichen, nicht nur Ziffern."
            :rules="[(v) => !!v || 'Bitte Passwort eingeben.']"
          />
          <q-checkbox v-model="agreed">
            Ich habe die
            <router-link to="/datenschutz">Datenschutzhinweise</router-link>
            gelesen und bin mit der Verarbeitung meiner Angaben zur Terminvereinbarung
            einverstanden. *
          </q-checkbox>
          <q-banner v-if="error" rounded role="alert">{{ error }}</q-banner>
          <q-btn
            color="primary"
            unelevated
            no-caps
            type="submit"
            class="full-width"
            label="Konto einrichten"
            :loading="busy"
            :disable="!agreed"
          />
        </q-form>
        <template v-else-if="state === 'exists'">
          <q-banner rounded role="alert" class="q-mb-lg">
            Für diese Adresse gibt es bereits ein Website-Konto. Bitte melden Sie sich an oder
            wenden Sie sich an die Praxis.
          </q-banner>
          <q-btn color="primary" unelevated no-caps to="/anmelden" label="Zum Login" />
        </template>
        <template v-else>
          <q-banner rounded role="alert" class="q-mb-lg">
            Dieser Einladungslink ist ungültig oder abgelaufen. Die Praxis sendet Ihnen gern eine neue
            Einladung. Haben Sie Ihr Konto schon eingerichtet? Dann melden Sie sich einfach an.
          </q-banner>
          <q-btn color="primary" unelevated no-caps to="/anmelden" label="Zum Login" />
        </template>
      </q-card-section>
    </q-card>
  </q-page>
</template>
