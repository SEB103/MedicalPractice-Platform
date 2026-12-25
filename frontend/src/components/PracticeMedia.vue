<script setup lang="ts">
import { apiMode } from '../config/api'
import type { MediaAsset } from '../types/content'
withDefaults(
  defineProps<{ asset: MediaAsset | null; ratio?: number; eager?: boolean; caption?: boolean }>(),
  { ratio: 1.15, eager: false, caption: true },
)
</script>
<template>
  <!-- A real website shows no placeholder for a missing picture. -->
  <figure v-if="asset || !apiMode" class="practice-media">
    <q-img
      v-if="asset"
      :src="asset.src"
      :srcset="asset.srcset"
      sizes="(max-width: 599px) 100vw, (max-width: 1023px) 80vw, 50vw"
      :alt="asset.alt"
      :ratio="ratio"
      :position="`${asset.focalPoint?.x ?? 50}% ${asset.focalPoint?.y ?? 50}%`"
      :loading="eager ? 'eager' : 'lazy'"
      :fetchpriority="eager ? 'high' : 'auto'"
      no-spinner
      no-transition
    >
      <template #error>
        <div class="absolute-full media-placeholder">
          <q-icon name="image_not_supported" size="40px" />
          <span>{{ $t('media.unavailable') }}</span>
        </div>
      </template>
    </q-img>
    <div
      v-else
      class="media-placeholder portrait-placeholder"
      role="img"
      :aria-label="$t('media.portrait_placeholder_label')"
    >
      <q-icon name="person_outline" size="88px" />
      <span>{{ $t('brand.doctor_name') }}</span>
      <small>{{ $t('media.portrait_pending') }}</small>
    </div>
    <figcaption v-if="caption && asset?.caption" class="text-caption muted q-mt-sm">
      {{ asset.caption }}
    </figcaption>
  </figure>
</template>
