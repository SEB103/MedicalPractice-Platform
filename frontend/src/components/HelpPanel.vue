<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { HELP_TOPICS } from '../help/topics'
import { useHelp } from '../composables/useHelp'
import HelpText from './HelpText.vue'
// Help for the current page: right-hand panel, opened by the "?" button, F1 or "?".
const route = useRoute()
const { isOpen, topic, open, close, handleKey } = useHelp()
const heading = ref<HTMLElement | null>(null)
function onKey(event: KeyboardEvent) {
  handleKey(event, route)
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
watch(isOpen, async (value) => {
  if (!value) return
  await nextTick()
  heading.value?.focus()
})
watch(topic, async () => {
  await nextTick()
  heading.value?.focus()
})
function onModel(value: boolean) {
  if (!value) close()
}
</script>
<template>
  <q-drawer
    :model-value="isOpen"
    side="right"
    overlay
    behavior="mobile"
    bordered
    :width="380"
    class="help-panel"
    @update:model-value="onModel"
  >
    <div v-if="isOpen" role="dialog" aria-labelledby="help-panel-title" class="q-pa-lg" data-testid="help-panel">
      <div class="row items-start no-wrap q-gutter-sm">
        <h2 id="help-panel-title" ref="heading" tabindex="-1" class="text-h6 q-my-none col">
          {{ $t(`help.topic.${topic}.title`) }}
        </h2>
        <q-btn flat round dense icon="close" :aria-label="$t('help.panel.close')" @click="close" />
      </div>
      <HelpText class="q-mt-md" :text="$t(`help.topic.${topic}.body`)" />
      <h3 class="text-subtitle2 q-mt-lg q-mb-sm">{{ $t('help.panel.related') }}</h3>
      <ul class="help-related q-pl-none q-my-none">
        <li v-for="related in HELP_TOPICS[topic]" :key="related">
          <q-btn flat dense no-caps align="left" icon-right="chevron_right" class="full-width" @click="open(related)">
            <span class="col text-left">{{ $t(`help.topic.${related}.title`) }}</span>
          </q-btn>
        </li>
      </ul>
      <q-btn flat no-caps color="primary" class="q-mt-md" to="/hilfe" icon="menu_book" :label="$t('help.panel.all')" @click="close" />
      <p class="text-caption muted q-mt-lg">{{ $t('help.panel.shortcut') }}</p>
    </div>
  </q-drawer>
</template>
<style scoped>
.help-related {
  list-style: none;
}
</style>
