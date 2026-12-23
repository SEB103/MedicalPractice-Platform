<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuasar } from 'quasar'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import ThemeControls from '../../components/ThemeControls.vue'
import AccountCard from '../../components/AccountCard.vue'
import LanguageSwitch from '../../components/LanguageSwitch.vue'
import { t } from '../../i18n'
const demo = useDemoStore()
const $q = useQuasar()
const saving = ref(false)
const reminders = computed(() => demo.me?.patient?.reminders_enabled ?? false)
async function setReminders(enabled: boolean) {
  saving.value = true
  try {
    demo.me = await authApi.updateContact({ reminders_enabled: enabled })
    $q.notify({ type: 'positive', message: enabled ? t('settings.reminders.on') : t('settings.reminders.off') })
  } catch {
    $q.notify({ type: 'negative', message: t('settings.save_failed') })
  } finally {
    saving.value = false
  }
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('nav.patient.settings')"
        :description="apiMode ? $t('settings.description') : $t('settings.demo_description')"
      />
      <div class="row q-col-gutter-lg">
        <div class="col-12 col-md-6">
          <q-card flat bordered>
            <q-card-section class="q-pa-lg">
              <h2 class="text-h6">{{ $t('common.display.label') }}</h2>
              <ThemeControls />
              <h3 class="text-subtitle1 q-mt-lg q-mb-sm">{{ $t('language.switch_label') }}</h3>
              <LanguageSwitch />
            </q-card-section>
          </q-card>
        </div>
        <div class="col-12 col-md-6">
          <q-card flat bordered>
            <q-card-section class="q-pa-lg">
              <h2 class="text-h6">{{ $t('settings.notifications') }}</h2>
              <template v-if="apiMode">
                <q-toggle
                  :model-value="reminders"
                  :disable="saving || !demo.me?.patient"
                  :label="$t('settings.reminders.label')"
                  @update:model-value="setReminders"
                />
                <p class="muted q-mt-md">
                  {{ $t('settings.reminders.text') }}
                </p>
              </template>
              <template v-else>
                <q-toggle v-model="demo.state.notifications" :label="$t('settings.reminders.demo_label')" />
                <p class="muted q-mt-md">
                  {{ $t('settings.reminders.demo_text') }}
                </p>
              </template>
              <q-separator class="q-my-lg" />
              <q-btn
                flat
                no-caps
                color="primary"
                to="/datenschutz"
                :label="$t('settings.privacy_link')"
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
