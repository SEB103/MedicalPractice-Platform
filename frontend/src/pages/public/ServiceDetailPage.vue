<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useDemoStore } from '../../stores/demo'
import { serviceFromRoute } from '../../services/service-catalog'
import { apiMode } from '../../config/api'
import { practices } from '../../mocks/practice'
import { isFilled } from '../../i18n'
import PageHeading from '../../components/PageHeading.vue'
const demo = useDemoStore()
const route = useRoute()
const service = computed(() =>
  apiMode
    ? demo.practice.services.find((s) => s.id === String(route.params.id))
    : serviceFromRoute(demo.state.theme, String(route.params.id)),
)
// Demo only: another design variant's service with the same title shares its texts.
const contentId = computed(
  () =>
    practices[demo.state.theme].services.find((s) => s.title === service.value?.title)?.id ??
    service.value?.id,
)
const content = computed(
  () =>
    demo.content.serviceDetails.find((s) => s.id === service.value?.id) ??
    demo.content.serviceDetails.find((s) => s.id === contentId.value) ??
    (service.value
      ? { id: service.value.id, introduction: service.value.description, sections: [], preparation: [] }
      : undefined),
)
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <q-btn
        flat
        no-caps
        icon="arrow_back"
        to="/leistungen"
        :label="$t('service.all')"
        class="q-mb-lg"
      />
      <template v-if="service && content">
        <PageHeading
          :title="service.title"
          :description="content.introduction"
          :eyebrow="$t('brand.tagline')"
        />
        <div class="row q-col-gutter-xl">
          <article class="col-12 col-md-8 article-copy">
            <section v-for="section in content.sections" :key="section.heading">
              <h2>{{ section.heading }}</h2>
              <p v-for="paragraph in section.paragraphs" :key="paragraph" class="muted">
                {{ paragraph }}
              </p>
            </section>
            <h2 v-if="content.preparation.length">{{ $t('service.preparation') }}</h2>
            <q-list v-if="content.preparation.length">
              <q-item v-for="tip in content.preparation" :key="tip">
                <q-item-section avatar><q-icon name="check" color="primary" /></q-item-section>
                <q-item-section>{{ tip }}</q-item-section>
              </q-item>
            </q-list>
            <h2 v-if="isFilled('service.costs.text')">{{ $t('service.costs.title') }}</h2>
            <p v-if="isFilled('service.costs.text')" class="muted">
              {{ $t('service.costs.text') }}
            </p>
          </article>
          <aside class="col-12 col-md-4">
            <q-card flat bordered class="q-pa-lg">
              <q-icon :name="service.icon" color="primary" size="40px" />
              <h2 class="text-h6 q-mt-lg">{{ $t('service.glance.title') }}</h2>
              <q-list separator>
                <q-item>
                  <q-item-section>{{ $t('service.glance.duration') }}</q-item-section>
                  <q-item-section side>{{ $t('common.minutes', { minutes: service.durationMinutes ?? 30 }) }}</q-item-section>
                </q-item>
                <q-item>
                  <q-item-section>{{ $t('service.glance.doctor') }}</q-item-section>
                  <q-item-section side>{{ $t('brand.doctor_name') }}</q-item-section>
                </q-item>
                <q-item>
                  <q-item-section>{{ $t('service.glance.place') }}</q-item-section>
                  <q-item-section side>{{ $t('brand.name') }}</q-item-section>
                </q-item>
              </q-list>
              <q-btn
                class="full-width q-mt-lg"
                color="primary"
                unelevated
                no-caps
                :to="{ path: '/termine', query: { service: service.id } }"
                :label="$t('service.request')"
              />
              <p v-if="!apiMode" class="text-caption muted q-mt-md q-mb-none">
                {{ $t('service.demo_note') }}
              </p>
            </q-card>
            <q-btn
              flat
              no-caps
              to="/patienteninformationen"
              :label="$t('service.questions')"
              class="q-mt-md"
            />
          </aside>
        </div>
      </template>
      <PageHeading
        v-else
        :title="$t('service.not_found.title')"
        :description="$t('service.not_found.text')"
      />
    </div>
  </q-page>
</template>
