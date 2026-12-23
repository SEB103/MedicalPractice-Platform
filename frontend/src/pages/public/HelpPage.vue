<script setup lang="ts">
import PageHeading from '../../components/PageHeading.vue'
import HelpText from '../../components/HelpText.vue'
import { HELP_TOPICS, type HelpTopic } from '../../help/topics'
const topics = Object.keys(HELP_TOPICS) as HelpTopic[]
function show(name: HelpTopic) {
  const el = document.getElementById('help-' + name)
  el?.scrollIntoView({ block: 'start' })
  el?.focus({ preventScroll: true })
}
</script>
<template>
  <q-page class="page-space">
    <div class="content-width">
      <PageHeading :title="$t('help.page.title')" :description="$t('help.page.description')" />
      <nav :aria-label="$t('help.page.title')" class="q-mb-xl">
        <q-chip v-for="name in topics" :key="name" clickable outline color="primary" @click="show(name)">
          {{ $t(`help.topic.${name}.title`) }}
        </q-chip>
      </nav>
      <section v-for="name in topics" :key="name" class="q-mb-xl">
        <h2 :id="'help-' + name" tabindex="-1" class="text-h6">{{ $t(`help.topic.${name}.title`) }}</h2>
        <HelpText :text="$t(`help.topic.${name}.body`)" />
      </section>
    </div>
  </q-page>
</template>
