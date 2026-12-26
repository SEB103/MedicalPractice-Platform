<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import { useDemoStore } from '../../stores/demo'
import { useSession } from '../../composables/useSession'
import PageHeading from '../../components/PageHeading.vue'
import ChangeEmailForm from '../../components/ChangeEmailForm.vue'
const demo = useDemoStore()
const { logout } = useSession()
const route = useRoute()
const router = useRouter()
const resent = ref(false)
async function resend() {
  await authApi.resendVerification().catch(() => undefined)
  resent.value = true
}
// The practice may have approved the account meanwhile: re-check on every visit.
onMounted(async () => {
  if (!apiMode) return
  await demo.refreshMe().catch(() => undefined)
  if (demo.state.role === 'approved') {
    const next = typeof route.query.next === 'string' && route.query.next.startsWith('/patient/')
    void router.replace(next ? String(route.query.next) : '/patient/overview')
  } else if (demo.state.role === 'visitor') void router.replace('/anmelden')
})
</script>
<template>
  <q-page class="page-space flex justify-center">
    <q-card flat bordered class="auth-card self-start">
      <q-card-section class="q-pa-lg">
        <q-icon name="hourglass_top" color="primary" size="48px" class="q-mb-lg" />
        <PageHeading
          :title="$t('auth.pending.title')"
          :description="$t('auth.pending.description')"
        />
        <q-banner v-if="apiMode && demo.me?.patient?.status === 'rejected'" rounded class="q-mb-lg">
          {{ $t('auth.pending.rejected') }}
        </q-banner>
        <q-banner v-else-if="!apiMode" rounded class="q-mb-lg">
          {{ $t('auth.pending.demo') }}
        </q-banner>
        <template v-else-if="demo.me && !demo.me.email_verified">
          <q-banner rounded class="q-mb-md" role="status">
            {{ $t('auth.pending.unverified') }}
            <template #action>
              <q-btn v-if="!resent" flat no-caps color="primary" :label="$t('account.resend_link')" @click="resend" />
              <span v-else>{{ $t('auth.pending.link_sent') }}</span>
            </template>
          </q-banner>
          <p class="q-mb-sm">
            {{ $t('account.signed_in_as') }} <strong>{{ demo.me.email }}</strong>
          </p>
          <ChangeEmailForm class="q-mb-lg" :open-label="$t('account.email.wrong_address')" />
        </template>
        <p v-else class="muted q-mb-lg">{{ $t('auth.pending.will_inform') }}</p>
        <q-btn color="primary" unelevated no-caps to="/termine" :label="$t('auth.pending.free_slots')" />
        <q-btn v-if="!apiMode" flat no-caps to="/anmelden?next=/patient/calendar" :label="$t('auth.pending.demo_continue')" />
        <q-btn flat no-caps :label="$t('layout.patient.logout')" @click="logout()" />
      </q-card-section>
    </q-card>
  </q-page>
</template>
