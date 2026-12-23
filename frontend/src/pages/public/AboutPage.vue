<script setup lang="ts">
import PageHeading from '../../components/PageHeading.vue'
import PracticeMedia from '../../components/PracticeMedia.vue'
import { useDemoStore } from '../../stores/demo'
const demo = useDemoStore()
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :title="$t('about.title')"
        :eyebrow="$t('brand.doctor_name')"
        :description="demo.practice.specialty"
      />
      <div class="row q-col-gutter-xl items-start">
        <div class="col-12 col-md-5">
          <PracticeMedia :asset="demo.content.portrait" :ratio="0.8" />
          <p class="text-caption muted q-mt-md">
            {{ $t('about.no_portrait') }}
          </p>
        </div>
        <div class="col-12 col-md-7 article-copy">
          <section v-for="section in demo.content.about" :key="section.heading">
            <h2>{{ section.heading }}</h2>
            <p v-for="p in section.paragraphs" :key="p" class="muted">{{ p }}</p>
          </section>
          <q-btn
            outline
            color="primary"
            no-caps
            to="/termine"
            :label="$t('about.request_first')"
          />
        </div>
      </div>
      <section class="section-space row q-col-gutter-xl">
        <div class="col-12 col-md-5">
          <p class="eyebrow text-primary">{{ $t('about.career.eyebrow') }}</p>
          <h2 class="section-title">{{ $t('about.career.title') }}</h2>
          <p class="muted">
            {{ $t('about.career.text') }}
          </p>
        </div>
        <div class="col-12 col-md-7">
          <q-list bordered separator class="rounded-borders">
            <q-item
              v-for="item in ['training', 'specialist', 'positions', 'education']"
              :key="item"
            >
              <q-item-section avatar><q-icon name="school" color="primary" /></q-item-section>
              <q-item-section>
                <q-item-label>{{ $t(`about.career.item.${item}`) }}</q-item-label>
                <q-item-label caption>
                  {{ $t('about.career.placeholder') }}
                </q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </div>
      </section>
      <q-card flat class="soft-panel q-pa-xl">
        <h2 class="section-title">{{ $t('about.questions.title') }}</h2>
        <p class="muted">
          {{ $t('about.questions.text') }}
        </p>
        <q-btn
          flat
          color="primary"
          no-caps
          to="/praxis"
          :label="$t('about.questions.link')"
          icon-right="arrow_forward"
        />
      </q-card>
    </div>
  </q-page>
</template>
