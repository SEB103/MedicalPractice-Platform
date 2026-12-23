<script setup lang="ts">
// Impressum and Datenschutz must be reachable from every page (§ 5 DDG, Art. 13 DSGVO).
const legalLinks = [
  { to: '/impressum', labelKey: 'legal.links.imprint' },
  { to: '/datenschutz', labelKey: 'legal.links.privacy' },
  { to: '/barrierefreiheit', labelKey: 'legal.links.accessibility' },
  { to: '/rechtliches', labelKey: 'legal.links.hub' },
]
</script>
<template>
  <nav :aria-label="$t('legal.links.nav_label')" class="row q-gutter-xs items-center">
    <q-btn v-for="link in legalLinks" :key="link.to" flat dense no-caps :to="link.to" :label="$t(link.labelKey)" />
  </nav>
</template>
