<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuasar, type QForm } from 'quasar'
import { authApi } from '../services/api'
import { fieldErrors } from '../services/http'
import { useDemoStore } from '../stores/demo'
import { useSession } from '../composables/useSession'
import { t } from '../i18n'
import ChangeEmailForm from './ChangeEmailForm.vue'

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

const message = (e: unknown) => (e instanceof Error ? e.message : t('errors.request_failed'))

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
      message: t('account.password.changed'),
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
    $q.notify({ type: 'positive', message: t('account.delete.done') })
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
      <h2 class="text-h6">{{ $t('account.title') }}</h2>
      <p class="q-mb-sm">
        {{ $t('account.signed_in_as') }}
        <strong>{{ demo.me?.email }}</strong>
      </p>
      <q-banner v-if="!verified" rounded class="q-mb-lg" role="status">
        {{ $t('account.unverified') }}
        <template #action>
          <q-btn
            v-if="!resent"
            flat
            no-caps
            color="primary"
            :label="$t('account.resend_link')"
            @click="resend"
          />
          <span v-else>{{ $t('account.link_sent') }}</span>
        </template>
      </q-banner>

      <ChangeEmailForm :open-label="$t('account.email.open')" />

      <h3 class="text-subtitle1 q-mt-lg q-mb-sm">{{ $t('account.password.title') }}</h3>
      <q-form ref="passwordForm" class="q-gutter-md" @submit="changePassword">
        <q-input
          v-model="current"
          outlined
          type="password"
          :label="$t('account.password.current')"
          autocomplete="current-password"
          :error="!!changeErrors.current_password"
          :error-message="changeErrors.current_password"
          :rules="[(v) => !!v || $t('account.password.current_required')]"
        />
        <q-input
          v-model="next"
          outlined
          type="password"
          :label="$t('account.password.new')"
          autocomplete="new-password"
          :hint="$t('auth.password.hint')"
          :error="!!changeErrors.new_password"
          :error-message="changeErrors.new_password"
          :rules="[(v) => !!v || $t('account.password.new_required')]"
        />
        <q-banner v-if="changeErrors.form" rounded role="alert">{{ changeErrors.form }}</q-banner>
        <q-btn
          color="primary"
          unelevated
          no-caps
          type="submit"
          :label="$t('account.password.title')"
          :loading="changing"
        />
      </q-form>

      <q-separator class="q-my-lg" />
      <h3 class="text-subtitle1 q-mt-none q-mb-sm">{{ $t('account.delete.title') }}</h3>
      <p class="muted">
        {{ $t('account.delete.summary') }}
      </p>
      <q-btn outline no-caps color="negative" :label="$t('account.delete.open')" @click="deleteOpen = true" />
    </q-card-section>
  </q-card>

  <q-dialog v-model="deleteOpen" @hide="resetDelete">
    <q-card class="auth-card">
      <q-card-section class="q-pa-lg">
        <h2 class="text-h6 q-mt-none">{{ $t('account.delete.confirm_title') }}</h2>
        <ul class="q-pl-md">
          <li>{{ $t('account.delete.point_login') }}</li>
          <li>{{ $t('account.delete.point_appointments') }}</li>
          <li v-if="approved">
            {{ $t('account.delete.point_record_kept') }}
          </li>
          <li v-else>{{ $t('account.delete.point_registration_deleted') }}</li>
        </ul>
        <q-form class="q-gutter-md" @submit="deleteAccount">
          <q-input
            v-model="deletePassword"
            outlined
            type="password"
            :label="$t('account.delete.password')"
            autocomplete="current-password"
            :error="!!deleteError"
            :error-message="deleteError"
            :rules="[(v) => !!v || $t('auth.password.required')]"
          />
          <div class="row q-gutter-sm justify-end">
            <q-btn v-close-popup flat no-caps :label="$t('common.action.cancel')" />
            <q-btn
              unelevated
              no-caps
              color="negative"
              type="submit"
              :label="$t('account.delete.title')"
              :loading="deleting"
            />
          </div>
        </q-form>
      </q-card-section>
    </q-card>
  </q-dialog>
</template>
