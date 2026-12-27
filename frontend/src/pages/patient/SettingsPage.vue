<script setup lang="ts">
import { computed, ref } from 'vue'
import { useQuasar } from 'quasar'
import { apiMode } from '../../config/api'
import { authApi } from '../../services/api'
import { practiceContact } from '../../services/practice-config'
import { useDemoStore } from '../../stores/demo'
import PageHeading from '../../components/PageHeading.vue'
import ThemeControls from '../../components/ThemeControls.vue'
import AccountCard from '../../components/AccountCard.vue'
import LanguageSwitch from '../../components/LanguageSwitch.vue'
import { t } from '../../i18n'
const demo = useDemoStore()
const $q = useQuasar()
const saving = ref(false)
type ReminderField = 'reminders_enabled' | 'phone_reminders_enabled'
// What the practice uses, and what is still on: a consent can always be withdrawn.
const reminders = computed(() => {
  const patient = demo.me?.patient
  const offered = practiceContact.reminders ?? { email: true, phone: false }
  const all: { field: ReminderField; label: string; offered: boolean; on: boolean }[] = [
    {
      field: 'reminders_enabled',
      label: t('settings.reminders.label'),
      offered: offered.email,
      on: patient?.reminders_enabled ?? false,
    },
    {
      field: 'phone_reminders_enabled',
      label: t('settings.phone_reminders.label'),
      offered: offered.phone,
      on: patient?.phone_reminders_enabled ?? false,
    },
  ]
  return all.filter((item) => item.offered || item.on)
})
async function setReminders(field: ReminderField, enabled: boolean) {
  saving.value = true
  try {
    demo.me = await authApi.updateContact({ [field]: enabled })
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
                <div v-for="item in reminders" :key="item.field">
                  <q-toggle
                    :model-value="item.on"
                    :disable="saving || !demo.me?.patient"
                    :label="item.label"
                    @update:model-value="(value: boolean) => setReminders(item.field, value)"
                  />
                </div>
                <p class="muted q-mt-md">
                  {{ $t(reminders.length ? 'settings.reminders.text' : 'settings.reminders.unused') }}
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
