<script setup lang="ts">
// Impressum and Datenschutz must be reachable from every page (§ 5 DDG, Art. 13 DSGVO).
const legalLinks = [
  { to: '/impressum', label: 'Impressum' },
  { to: '/datenschutz', label: 'Datenschutz' },
  { to: '/barrierefreiheit', label: 'Barrierefreiheit' },
  { to: '/rechtliches', label: 'Rechtliches' },
]
</script>
<template>
  <nav aria-label="Rechtliche Informationen" class="row q-gutter-xs items-center">
    <q-btn v-for="link in legalLinks" :key="link.to" flat dense no-caps :to="link.to" :label="link.label" />
  </nav>
</template>
