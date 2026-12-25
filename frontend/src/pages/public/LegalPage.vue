<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import PageHeading from '../../components/PageHeading.vue'
import LegalLinks from '../../components/LegalLinks.vue'
import { legalPages, type LegalContent } from '../../mocks/legal'
import { formatDate } from '../../utils/format'
import { language, t } from '../../i18n'
const route = useRoute()
const loaded = computed<LegalContent | undefined>(() => legalPages[route.path.slice(1)])
// Without the CMS text (server unreachable) say so instead of showing a draft of the demo.
const page = computed<LegalContent>(
  () => loaded.value ?? { title: t(String(route.meta.titleKey)), intro: t('errors.content_load'), sections: [], sources: [] },
)
// Legal texts: German is binding; an English page is a translation, else the German page is shown.
const textLanguage = computed(() => page.value.language ?? 'de')
const languageNote = computed(() =>
  language.value === 'de'
    ? ''
    : textLanguage.value === 'en'
      ? 'legal.page.translation_note'
      : 'legal.page.german_only',
)
const reviewed = computed(() =>
  page.value.reviewedAt
    ? formatDate(new Date(page.value.reviewedAt + 'T12:00:00'), 'long')
    : '',
)
function scrollToSection(index: number) {
  const el = document.getElementById('legal-' + index)
  el?.scrollIntoView({ block: 'start' })
  el?.focus({ preventScroll: true })
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading
        :lang="textLanguage"
        :title="page.title"
        :description="page.intro"
        :eyebrow="$t('legal.links.nav_label')"
      />
      <q-banner v-if="languageNote" rounded class="q-mb-md" role="note" data-testid="legal-language-note">
        <template #avatar><q-icon name="translate" color="primary" /></template>
        {{ $t(languageNote) }}
      </q-banner>
      <p v-if="reviewed" class="text-caption muted q-mb-xl">{{ $t('legal.page.reviewed', { date: reviewed }) }}</p>
      <q-banner v-else-if="loaded" rounded class="q-mb-xl" role="note">
        <template #avatar><q-icon name="info_outline" color="primary" /></template>
        {{ $t('legal.page.draft') }}
      </q-banner>
      <div v-if="page.sections.length" class="row q-col-gutter-xl">
        <aside class="col-12 col-md-4" :lang="textLanguage">
          <q-card flat bordered class="q-pa-md">
            <p class="eyebrow q-pa-sm">{{ $t('legal.page.on_this_page') }}</p>
            <q-list>
              <q-item
                v-for="(section, i) in page.sections"
                :key="section.heading"
                clickable
                @click="scrollToSection(i)"
              >
                <q-item-section>
                  {{ String(i + 1).padStart(2, '0') }} · {{ section.heading }}
                </q-item-section>
              </q-item>
            </q-list>
          </q-card>
        </aside>
        <article class="col-12 col-md-8 article-copy" :lang="textLanguage">
          <section
            v-for="(section, i) in page.sections"
            :key="section.heading"
            class="legal-section"
          >
            <h2 :id="'legal-' + i" tabindex="-1">{{ section.heading }}</h2>
            <p class="muted">{{ section.text }}</p>
          </section>
          <section v-if="!reviewed && page.sources.length" class="q-mt-xl">
            <h2>{{ $t('legal.page.sources') }}</h2>
            <ul>
              <li v-for="source in page.sources" :key="source.url">
                <a :href="source.url" target="_blank" rel="noopener noreferrer">
                  {{ $t('common.link.new_window', { label: source.label }) }}
                </a>
              </li>
            </ul>
            <p class="text-caption muted">
              {{ $t('legal.page.sources_note') }}
            </p>
          </section>
        </article>
      </div>
      <q-separator class="q-my-xl" />
      <LegalLinks />
    </div>
  </q-page>
</template>
