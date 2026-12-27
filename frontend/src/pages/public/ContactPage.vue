<script setup lang="ts">
import { computed } from 'vue'
import { apiMode } from '../../config/api'
import { consultationHours, practiceContact, mapLinks, phoneLink } from '../../services/practice-config'
import ContactForm from '../../components/ContactForm.vue'
import PageHeading from '../../components/PageHeading.vue'
import PracticeMedia from '../../components/PracticeMedia.vue'
import { useDemoStore } from '../../stores/demo'
const demo = useDemoStore()
const contact = practiceContact
const maps = computed(() => mapLinks(contact))
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('contact.title')"
        :eyebrow="$t('practice.access.link')"
        :description="$t('contact.description')"
      />
      <div class="row q-col-gutter-xl">
        <div class="col-12 col-md-6">
          <q-card flat bordered class="q-pa-lg">
            <h2 class="section-title">{{ $t('brand.name') }}</h2>
            <p class="muted">
              {{ $t('brand.doctor_name') }}
              <br />
              <template v-if="contact.locationLabel">
                {{ contact.locationLabel }}
                <br />
              </template>
              <template v-if="contact.address">
                {{ contact.address }}
                <br />
              </template>
              <a v-if="contact.email" :href="'mailto:' + contact.email">{{ contact.email }}</a>
              <template v-if="!apiMode">{{ $t('contact.email_demo') }}</template>
            </p>
            <q-btn
              v-if="contact.phone"
              outline
              no-caps
              icon="call"
              :href="phoneLink(contact.phone)"
              :label="contact.phone"
            />
            <p v-else-if="!apiMode" class="muted">
              {{ $t('contact.no_phone') }}
            </p>
            <p v-if="contact.phone && contact.phoneNotice" class="muted">{{ contact.phoneNotice }}</p>
            <template v-if="contact.telephoneHours">
              <h3 class="text-h6 q-mt-lg">{{ $t('contact.phone_hours') }}</h3>
              <p>{{ contact.telephoneHours }}</p>
              <q-separator class="q-my-lg" />
            </template>
            <template v-if="consultationHours.length">
              <h3 class="text-h6 q-mt-lg">{{ $t('contact.hours') }}</h3>
              <q-list separator>
                <q-item v-for="[day, hour] in consultationHours" :key="day">
                  <q-item-section>
                    <q-item-label>{{ day }}</q-item-label>
                    <q-item-label class="text-caption muted">{{ hour }}</q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
            </template>
            <p class="text-caption muted q-mt-md">
              {{ $t('contact.by_appointment') }}
            </p>
            <q-btn color="primary" unelevated no-caps to="/termine" :label="$t('common.action.book')" />
          </q-card>
        </div>
        <div class="col-12 col-md-6">
          <PracticeMedia :asset="demo.content.hero.image" :ratio="1.5" />
          <q-card v-if="maps" flat class="soft-panel q-pa-lg q-mt-lg">
            <q-icon name="location_on" color="primary" size="32px" />
            <h2 class="text-h6 q-mt-md">{{ $t('contact.directions.title') }}</h2>
            <p class="muted">
              {{ $t('contact.directions.text') }}
            </p>
            <div class="row q-gutter-sm q-mb-md">
              <q-btn
                outline
                color="primary"
                no-caps
                icon="map"
                :label="$t('contact.directions.map')"
                :href="maps.map"
                target="_blank"
                rel="noopener noreferrer"
              />
              <q-btn
                outline
                color="primary"
                no-caps
                icon="directions"
                :label="$t('contact.directions.route')"
                :href="maps.route"
                target="_blank"
                rel="noopener noreferrer"
              />
            </div>
            <p class="text-caption muted q-mb-none">
              {{ $t('contact.directions.note') }}
            </p>
          </q-card>
        </div>
      </div>
      <ContactForm v-if="contact.formEnabled" class="q-mt-xl" />
      <section class="section-space row q-col-gutter-xl">
        <div class="col-12 col-md-6">
          <h2 class="section-title">{{ $t('contact.question.title') }}</h2>
          <p class="muted">
            {{ $t('contact.question.text') }}
          </p>
          <q-btn
            flat
            no-caps
            color="primary"
            to="/patienteninformationen"
            :label="$t('contact.question.link')"
            icon-right="arrow_forward"
          />
        </div>
        <div class="col-12 col-md-6">
          <q-banner rounded>
            {{ $t('contact.no_medical') }}
          </q-banner>
        </div>
      </section>
    </div>
  </q-page>
</template>
