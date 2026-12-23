<script setup lang="ts">
import { ref } from 'vue'
import { computed } from 'vue'
import { apiMode } from '../config/api'
import { useDemoStore } from '../stores/demo'
import { useSession } from '../composables/useSession'
import { patientLinks } from '../mocks/practice'
import BrandLogo from '../components/BrandLogo.vue'
import ThemeControls from '../components/ThemeControls.vue'
import LegalLinks from '../components/LegalLinks.vue'
import LanguageSwitch from '../components/LanguageSwitch.vue'
import HelpPanel from '../components/HelpPanel.vue'
import { helpTopicFor, useHelp } from '../composables/useHelp'
const help = useHelp()
const drawer = ref(false)
const { logout } = useSession()
const demo = useDemoStore()
const initials = computed(() =>
  demo.profile.name
    .split(' ')
    .map((part) => part[0] ?? '')
    .join('')
    .slice(0, 2)
    .toUpperCase(),
)
</script>
<template>
  <q-layout view="hHh Lpr fff" class="patient-layout">
    <a
      class="skip-link"
      href="#patient-content"
      @click.prevent="($refs.main as HTMLElement)?.focus()"
    >
      {{ $t('layout.skip_to_content') }}
    </a>
    <q-header bordered style="color: var(--ink)">
      <div v-if="!apiMode" class="preview-notice">{{ $t('layout.demo_notice') }}</div>
      <q-toolbar class="site-toolbar" style="min-height: 70px">
        <q-btn
          flat
          round
          icon="menu"
          :aria-label="$t('layout.patient.open_menu')"
          :aria-expanded="drawer"
          aria-controls="patient-menu"
          @click="drawer = !drawer"
        />
        <BrandLogo compact />
        <q-chip outline color="primary" class="gt-xs">{{ $t('layout.patient.portal') }}</q-chip>
        <q-space />
        <LanguageSwitch />
        <q-btn
          flat
          round
          icon="help_outline"
          :aria-label="$t('common.help.open')"
          data-testid="help-open"
          @click="help.open(helpTopicFor($route))"
        />
        <q-btn flat round icon="contrast" :aria-label="$t('layout.display_choose')">
          <q-menu>
            <div class="q-pa-md" style="width: 240px"><ThemeControls /></div>
          </q-menu>
        </q-btn>
        <q-btn
          flat
          no-caps
          icon="logout"
          :label="$q.screen.gt.xs ? $t('layout.patient.logout') : undefined"
          :aria-label="$t('layout.patient.logout')"
          @click="logout"
        />
      </q-toolbar>
    </q-header>
    <q-drawer id="patient-menu" v-model="drawer" show-if-above :width="252" bordered>
      <div class="q-pa-lg">
        <q-avatar size="48px" color="primary" text-color="white">{{ initials }}</q-avatar>
        <div class="text-subtitle1 q-mt-md">{{ demo.profile.name }}</div>
        <div class="muted text-caption">{{ apiMode ? $t('layout.patient.account') : $t('layout.patient.demo_account') }}</div>
      </div>
      <q-separator />
      <q-list padding role="presentation">
        <q-item
          v-for="link in patientLinks"
          :key="link.to"
          clickable
          :to="link.to"
          active-class="text-primary"
          @click="drawer = $q.screen.gt.sm"
        >
          <q-item-section avatar><q-icon :name="link.icon" /></q-item-section>
          <q-item-section>{{ $t(link.labelKey) }}</q-item-section>
        </q-item>
      </q-list>
      <div class="q-pa-md">
        <q-banner v-if="!apiMode" rounded class="bg-transparent text-caption muted">
          {{ $t('layout.patient.demo_storage') }}
        </q-banner>
        <q-btn flat no-caps icon="arrow_back" to="/" :label="$t('layout.patient.back_to_site')" />
      </div>
    </q-drawer>
    <HelpPanel />
    <q-page-container>
      <div id="patient-content" ref="main" tabindex="-1"><router-view /></div>
      <footer class="q-px-md q-pb-lg row justify-center"><LegalLinks /></footer>
    </q-page-container>
    <q-footer bordered class="patient-bottom-nav lt-md">
      <q-tabs no-caps active-color="primary" indicator-color="primary" align="justify" dense>
        <q-route-tab to="/patient/overview" icon="space_dashboard" :label="$t('layout.patient.tab.overview')" />
        <q-route-tab to="/patient/calendar" icon="calendar_month" :label="$t('layout.patient.tab.book')" />
        <q-route-tab to="/patient/appointments" icon="event_note" :label="$t('layout.patient.tab.appointments')" />
        <q-route-tab to="/patient/profile" icon="person_outline" :label="$t('layout.patient.tab.profile')" />
      </q-tabs>
    </q-footer>
  </q-layout>
</template>
