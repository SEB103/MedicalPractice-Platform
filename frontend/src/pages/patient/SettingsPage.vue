<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuasar } from 'quasar'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import ThemeControls from '../../components/ThemeControls.vue'
import AccountCard from '../../components/AccountCard.vue'
const demo = useDemoStore()
const $q = useQuasar()
const saving = ref(false)
const reminders = computed(() => demo.me?.patient?.reminders_enabled ?? false)
async function setReminders(enabled: boolean) {
  saving.value = true
  try {
    demo.me = await authApi.updateContact({ reminders_enabled: enabled })
    $q.notify({ type: 'positive', message: enabled ? 'Erinnerungen eingeschaltet.' : 'Erinnerungen ausgeschaltet.' })
  } catch {
    $q.notify({ type: 'negative', message: 'Die Einstellung konnte nicht gespeichert werden.' })
  } finally {
    saving.value = false
  }
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        title="Einstellungen"
        :description="
          apiMode
            ? 'Darstellung, Benachrichtigungen und Ihr Konto.'
            : 'Passen Sie die Darstellung an. Änderungen werden automatisch lokal gespeichert.'
        "
      />
      <div class="row q-col-gutter-lg">
        <div class="col-12 col-md-6">
          <q-card flat bordered>
            <q-card-section class="q-pa-lg">
              <h2 class="text-h6">Darstellung</h2>
              <ThemeControls />
            </q-card-section>
          </q-card>
        </div>
        <div class="col-12 col-md-6">
          <q-card flat bordered>
            <q-card-section class="q-pa-lg">
              <h2 class="text-h6">Benachrichtigungen</h2>
              <template v-if="apiMode">
                <q-toggle
                  :model-value="reminders"
                  :disable="saving || !demo.me?.patient"
                  label="Terminerinnerung per E-Mail"
                  @update:model-value="setReminders"
                />
                <p class="muted q-mt-md">
                  Die Erinnerung kommt vor bestätigten Terminen. Über Entscheidungen der Praxis zu
                  Ihren Terminen informieren wir Sie unabhängig davon per E-Mail.
                </p>
              </template>
              <template v-else>
                <q-toggle v-model="demo.state.notifications" label="Terminerinnerungen · Demo" />
                <p class="muted q-mt-md">
                  Die Einstellung wird gespeichert. Es werden keine E-Mails oder Benachrichtigungen
                  versendet.
                </p>
              </template>
              <q-separator class="q-my-lg" />
              <q-btn
                flat
                no-caps
                color="primary"
                to="/datenschutz"
                label="Informationen zum Datenschutz"
                icon-right="arrow_forward"
              />
            </q-card-section>
          </q-card>
        </div>
        <div v-if="apiMode && demo.me" class="col-12 col-md-6">
          <AccountCard />
        </div>
      </div>
    </div>
  </q-page>
</template>
