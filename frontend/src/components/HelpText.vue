<script setup lang="ts">
import { computed } from 'vue'
// Safe output of help texts the practice may edit: plain text only (never v-html).
// A blank line starts a new paragraph; lines starting with "- " form a list.
const props = defineProps<{ text: string }>()
type Block = { kind: 'p'; text: string } | { kind: 'ul'; items: string[] }
const blocks = computed<Block[]>(() =>
  props.text
    .split(/\n\s*\n/)
    .map((chunk) => chunk.split('\n').map((line) => line.trim()).filter(Boolean))
    .filter((lines) => lines.length)
    .map((lines) =>
      lines.every((line) => line.startsWith('- '))
        ? { kind: 'ul' as const, items: lines.map((line) => line.slice(2)) }
        : { kind: 'p' as const, text: lines.join(' ') },
    ),
)
</script>
<template>
  <div class="help-text">
    <template v-for="(block, i) in blocks" :key="i">
      <ul v-if="block.kind === 'ul'">
        <li v-for="item in block.items" :key="item">{{ item }}</li>
      </ul>
      <p v-else>{{ block.text }}</p>
    </template>
  </div>
</template>
