<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuasar, type QForm } from 'quasar'
import { authApi } from '../services/api'
import { fieldErrors } from '../services/http'
import { useDemoStore } from '../stores/demo'
import { useSession } from '../composables/useSession'

const demo = useDemoStore()
const $q = useQuasar()
const { logout } = useSession()

const verified = computed(() => demo.me?.email_verified ?? true)
const approved = computed(() => demo.me?.patient?.status === 'approved')
const resent = ref(false)

const passwordForm = ref<QForm | null>(null)
const current = ref('')
const next = ref('')
const changing = ref(false)
const changeErrors = ref<Record<string, string>>({})

const deleteOpen = ref(false)
const deletePassword = ref('')
const deleting = ref(false)
const deleteError = ref('')

const message = (e: unknown) => (e instanceof Error ? e.message : 'Die Anfrage ist fehlgeschlagen.')

async function resend() {
  try {
    await authApi.resendVerification()
    resent.value = true
  } catch (e) {
    $q.notify({ type: 'negative', message: message(e) })
  }
}

async function changePassword() {
  changing.value = true
  changeErrors.value = {}
  try {
    await authApi.changePassword(current.value, next.value)
    current.value = ''
    next.value = ''
    passwordForm.value?.resetValidation()
    $q.notify({
      type: 'positive',
      message: 'Passwort geändert. Auf anderen Geräten sind Sie jetzt abgemeldet.',
    })
  } catch (e) {
    const fields = fieldErrors(e)
    changeErrors.value = Object.keys(fields).length ? fields : { form: message(e) }
  } finally {
    changing.value = false
  }
}

function resetDelete() {
  deletePassword.value = ''
  deleteError.value = ''
}

async function deleteAccount() {
  deleting.value = true
  deleteError.value = ''
  try {
    await authApi.deleteAccount(deletePassword.value)
    deleteOpen.value = false
    await logout()
    $q.notify({ type: 'positive', message: 'Ihr Konto wurde gelöscht.' })
  } catch (e) {
    deleteError.value = fieldErrors(e).password ?? message(e)
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <q-card flat bordered>
    <q-card-section class="q-pa-lg">
      <h2 class="text-h6">Konto</h2>
      <p class="q-mb-sm">
        Angemeldet als
        <strong>{{ demo.me?.email }}</strong>
      </p>
      <q-banner v-if="!verified" rounded class="q-mb-lg" role="status">
        Ihre E-Mail-Adresse ist noch nicht bestätigt. Bis dahin senden wir Ihnen keine Nachrichten
        zu Ihren Terminen.
        <template #action>
          <q-btn
            v-if="!resent"
            flat
            no-caps
            color="primary"
            label="Link erneut senden"
            @click="resend"
          />
          <span v-else>Link gesendet. Bitte prüfen Sie Ihr Postfach.</span>
        </template>
      </q-banner>

      <h3 class="text-subtitle1 q-mt-lg q-mb-sm">Passwort ändern</h3>
      <q-form ref="passwordForm" class="q-gutter-md" @submit="changePassword">
        <q-input
          v-model="current"
          outlined
          type="password"
          label="Aktuelles Passwort"
          autocomplete="current-password"
          :error="!!changeErrors.current_password"
          :error-message="changeErrors.current_password"
          :rules="[(v) => !!v || 'Bitte aktuelles Passwort eingeben.']"
        />
        <q-input
          v-model="next"
          outlined
          type="password"
          label="Neues Passwort"
          autocomplete="new-password"
          hint="Mindestens 8 Zeichen, nicht nur Ziffern."
          :error="!!changeErrors.new_password"
          :error-message="changeErrors.new_password"
          :rules="[(v) => !!v || 'Bitte neues Passwort eingeben.']"
        />
        <q-banner v-if="changeErrors.form" rounded role="alert">{{ changeErrors.form }}</q-banner>
        <q-btn
          color="primary"
          unelevated
          no-caps
          type="submit"
          label="Passwort ändern"
          :loading="changing"
        />
      </q-form>

      <q-separator class="q-my-lg" />
      <h3 class="text-subtitle1 q-mt-none q-mb-sm">Konto löschen</h3>
      <p class="muted">
        Ihr Zugang zur Website wird gelöscht, offene Anfragen und künftige Termine werden abgesagt.
      </p>
      <q-btn outline no-caps color="negative" label="Konto löschen …" @click="deleteOpen = true" />
    </q-card-section>
  </q-card>

  <q-dialog v-model="deleteOpen" @hide="resetDelete">
    <q-card class="auth-card">
      <q-card-section class="q-pa-lg">
        <h2 class="text-h6 q-mt-none">Konto endgültig löschen?</h2>
        <ul class="q-pl-md">
          <li>Sie können sich danach nicht mehr anmelden.</li>
          <li>Offene Terminanfragen und künftige Termine werden abgesagt.</li>
          <li v-if="approved">
            Ihre Patientenakte und bisherige Termine bleiben in der Praxis gespeichert, weil die
            Praxis gesetzlich zur Aufbewahrung verpflichtet ist.
          </li>
          <li v-else>Ihre Registrierungsdaten werden ebenfalls gelöscht.</li>
        </ul>
        <q-form class="q-gutter-md" @submit="deleteAccount">
          <q-input
            v-model="deletePassword"
            outlined
            type="password"
            label="Passwort zur Bestätigung"
            autocomplete="current-password"
            :error="!!deleteError"
            :error-message="deleteError"
            :rules="[(v) => !!v || 'Bitte Passwort eingeben.']"
          />
          <div class="row q-gutter-sm justify-end">
            <q-btn v-close-popup flat no-caps label="Abbrechen" />
            <q-btn
              unelevated
              no-caps
              color="negative"
              type="submit"
              label="Konto löschen"
              :loading="deleting"
            />
          </div>
        </q-form>
      </q-card-section>
    </q-card>
  </q-dialog>
</template>
