<script setup lang="ts">
import { apiMode } from '../config/api'
import { ref } from 'vue'
import { useDemoStore } from '../stores/demo'
import { publicLinks } from '../mocks/practice'
import BrandLogo from '../components/BrandLogo.vue'
import ThemeControls from '../components/ThemeControls.vue'
import LegalLinks from '../components/LegalLinks.vue'
import LanguageSwitch from '../components/LanguageSwitch.vue'
import HelpPanel from '../components/HelpPanel.vue'
import { helpTopicFor, useHelp } from '../composables/useHelp'
const help = useHelp()
const menu = ref(false)
const demo = useDemoStore()
</script>
<template>
  <q-layout view="hHh lpR fff" class="public-layout">
    <a class="skip-link" href="#main-content" @click.prevent="($refs.main as HTMLElement)?.focus()">
      {{ $t('layout.skip_to_content') }}
    </a>
    <q-header bordered class="text-inherit" style="color: var(--ink)">
      <div v-if="!apiMode" class="preview-notice">{{ $t('layout.demo_notice') }}</div>
      <q-toolbar class="site-toolbar q-px-md" style="min-height: 76px">
        <BrandLogo />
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
        <nav class="gt-md row" :aria-label="$t('layout.main_nav')">
          <q-btn
            v-for="link in publicLinks"
            :key="link.to"
            flat
            no-caps
            :to="link.to"
            :label="$t(link.labelKey)"
            :exact="link.to === '/'"
          />
        </nav>
        <q-btn
          color="primary"
          unelevated
          no-caps
          icon="person_outline"
          :label="$t('layout.patient_area')"
          :to="demo.state.role === 'approved' ? '/patient/overview' : '/anmelden'"
          class="q-ml-sm portal-entry"
        />
        <q-btn
          flat
          round
          icon="menu"
          :aria-label="$t('layout.open_nav')"
          :aria-expanded="menu"
          aria-controls="public-menu"
          class="lt-lg q-ml-xs"
          @click="menu = !menu"
        />
      </q-toolbar>
    </q-header>
    <q-drawer id="public-menu" v-model="menu" overlay bordered side="right" :width="280">
      <q-list padding>
        <q-item-label header>{{ $t('brand.name') }}</q-item-label>
        <q-item
          v-for="link in publicLinks"
          :key="link.to"
          clickable
          :to="link.to"
          :exact="link.to === '/'"
          @click="menu = false"
        >
          <q-item-section>{{ $t(link.labelKey) }}</q-item-section>
        </q-item>
        <q-item clickable to="/patienteninformationen" @click="menu = false">
          <q-item-section>{{ $t('nav.public.patient_info') }}</q-item-section>
        </q-item>
      </q-list>
    </q-drawer>
    <HelpPanel />
    <q-page-container>
      <div id="main-content" ref="main" tabindex="-1">
        <q-banner v-if="demo.publicContentError" role="status" class="q-ma-md">
          {{ demo.publicContentError }}
        </q-banner>
        <router-view />
      </div>
    </q-page-container>
    <q-footer class="bg-transparent" style="color: var(--ink)">
      <q-separator />
      <div class="content-width q-pa-lg row q-col-gutter-lg footer-brand">
        <div class="col-12 col-md-5">
          <BrandLogo />
          <p class="muted q-mt-sm">
            {{ demo.practice.specialty }}
            <br />
            {{ $t('layout.footer.doctor_line') }}
          </p>
          <p v-if="!apiMode" class="text-caption muted">{{ $t('layout.footer.fictional') }}</p>
        </div>
        <div class="col-12 col-md-7 row q-gutter-sm items-start justify-end">
          <q-btn flat no-caps to="/patienteninformationen" :label="$t('nav.public.patient_info')" />
          <q-btn flat no-caps to="/kontakt" :label="$t('nav.public.contact')" />
          <LegalLinks />
        </div>
      </div>
    </q-footer>
  </q-layout>
</template>
