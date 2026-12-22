<script setup lang="ts">
import PageHeading from '../../components/PageHeading.vue'
const pages = [
  { to: '/impressum', icon: 'badge', title: 'Impressum', text: 'Anbieter, berufsrechtliche Angaben und Kontakt nach § 5 DDG.' },
  { to: '/datenschutz', icon: 'shield', title: 'Datenschutzerklärung', text: 'Welche Daten Website und Patientenportal verarbeiten, wozu und wie lange.' },
  { to: '/patientendatenschutz', icon: 'medical_information', title: 'Patienteninformation zum Datenschutz', text: 'Datenschutz bei der Behandlung in der Praxis.' },
  { to: '/cookies', icon: 'cookie', title: 'Cookies & Speicher', text: 'Alle Cookies und Browserspeicher mit Zweck und Speicherdauer.' },
  { to: '/barrierefreiheit', icon: 'accessibility_new', title: 'Barrierefreiheit', text: 'Stand der Barrierefreiheit und wie Sie uns Barrieren melden.' },
  { to: '/lizenzen', icon: 'code', title: 'Lizenzen & Technologien', text: 'Verwendete Open-Source-Software und ihre Lizenzen.' },
]
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        title="Rechtliches"
        eyebrow="Rechtliche Informationen"
        description="Alle rechtlichen Informationen zu dieser Website und zum Patientenportal an einem Ort."
      />
      <ul class="q-pl-md q-mb-xl">
        <li>Nur technisch notwendige Cookies – kein Tracking, keine Werbung, daher kein Cookie-Banner.</li>
        <li>Keine Schriftarten, Karten oder Videos von fremden Servern.</li>
        <li>Termin- und Gesundheitsdaten werden nicht in Ihrem Browser gespeichert.</li>
        <li>Ihr Konto können Sie im Patientenportal jederzeit selbst löschen.</li>
      </ul>
      <div class="row q-col-gutter-md">
        <div v-for="page in pages" :key="page.to" class="col-12 col-sm-6 col-md-4">
          <q-card flat bordered class="full-height">
            <q-item clickable :to="page.to" class="q-pa-md full-height">
              <q-item-section avatar><q-icon :name="page.icon" color="primary" size="md" /></q-item-section>
              <q-item-section>
                <q-item-label class="text-subtitle1">{{ page.title }}</q-item-label>
                <q-item-label caption>{{ page.text }}</q-item-label>
              </q-item-section>
            </q-item>
          </q-card>
        </div>
      </div>
    </div>
  </q-page>
</template>
