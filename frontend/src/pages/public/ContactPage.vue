<script setup lang="ts">
import { practiceContact, mapLinks, phoneLink } from '../../services/practice-config'
import PageHeading from '../../components/PageHeading.vue'
import PracticeMedia from '../../components/PracticeMedia.vue'
import { useDemoStore } from '../../stores/demo'
const demo = useDemoStore()
const contact = practiceContact
const hours = contact.consultationHours
const maps = mapLinks(contact)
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
              {{ contact.locationLabel }}
              <br />
              {{ contact.address }}
              <br />
              <a :href="'mailto:' + contact.email">{{ contact.email }}</a>
              {{ $t('contact.email_demo') }}
            </p>
            <q-btn
              v-if="contact.phone"
              outline
              no-caps
              icon="call"
              :href="phoneLink(contact.phone)"
              :label="contact.phone"
            />
            <p v-else class="muted">
              {{ $t('contact.no_phone') }}
            </p>
            <p v-if="contact.phone && contact.phoneNotice" class="muted">{{ contact.phoneNotice }}</p>
            <h3 class="text-h6">{{ $t('contact.phone_hours') }}</h3>
            <p>{{ contact.telephoneHours }}</p>
            <q-separator class="q-my-lg" />
            <h3 class="text-h6">{{ $t('contact.hours_demo') }}</h3>
            <q-list separator>
              <q-item v-for="[day, hour] in hours" :key="day">
                <q-item-section>
                  <q-item-label>{{ day }}</q-item-label>
                  <q-item-label caption>{{ hour }}</q-item-label>
                </q-item-section>
              </q-item>
            </q-list>
            <p class="text-caption muted q-mt-md">
              {{ $t('contact.by_appointment') }}
            </p>
            <q-btn color="primary" unelevated no-caps to="/termine" :label="$t('common.action.book')" />
          </q-card>
        </div>
        <div class="col-12 col-md-6">
          <PracticeMedia :asset="demo.content.hero.image" :ratio="1.5" />
          <q-card flat class="soft-panel q-pa-lg q-mt-lg">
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
                :disable="!maps"
                :href="maps?.map"
                target="_blank"
                rel="noopener noreferrer"
              />
              <q-btn
                outline
                color="primary"
                no-caps
                icon="directions"
                :label="$t('contact.directions.route')"
                :disable="!maps"
                :href="maps?.route"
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
