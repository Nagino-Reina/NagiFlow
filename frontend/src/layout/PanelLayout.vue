<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { usePreferencesStore } from '@/stores/preferences'

import PaneDivider from './PaneDivider.vue'
import { clampSize, largestSize, sidePanelsOverlay, SMALLEST_HEIGHT, SMALLEST_WIDTH } from './sizes'

const { t } = useI18n()
const { panels } = usePreferencesStore()

const windowWidth = ref(window.innerWidth)
const windowHeight = ref(window.innerHeight)
const onResize = () => {
  windowWidth.value = window.innerWidth
  windowHeight.value = window.innerHeight
}
onMounted(() => window.addEventListener('resize', onResize))
onBeforeUnmount(() => window.removeEventListener('resize', onResize))

const widest = computed(() => largestSize(windowWidth.value, SMALLEST_WIDTH))
const tallest = computed(() => largestSize(windowHeight.value, SMALLEST_HEIGHT))

// A stored size can exceed what a smaller window allows.
const assetWidth = computed(() =>
  clampSize(panels.asset.size, { min: SMALLEST_WIDTH, max: widest.value }),
)
const detailWidth = computed(() =>
  clampSize(panels.detail.size, { min: SMALLEST_WIDTH, max: widest.value }),
)
const lowerHeight = computed(() =>
  clampSize(panels.lower.size, { min: SMALLEST_HEIGHT, max: tallest.value }),
)

const overlay = computed(() =>
  sidePanelsOverlay(windowWidth.value, assetWidth.value, detailWidth.value),
)
function closeOverlaidPanels() {
  if (!overlay.value) return
  panels.asset.collapsed = true
  panels.detail.collapsed = true
}
watch(overlay, closeOverlaidPanels, { immediate: true })
</script>

<template>
  <div class="panels" :class="{ overlay }">
    <aside
      v-show="!panels.asset.collapsed"
      id="asset-panel"
      class="panel side asset"
      :aria-label="t('regions.assetPanel')"
      :style="{ width: assetWidth + 'px' }"
    >
      <slot name="assets" />
    </aside>
    <PaneDivider
      v-model="panels.asset"
      orientation="vertical"
      :min="SMALLEST_WIDTH"
      :max="widest"
      :label="t('regions.assetPanel')"
      controls="asset-panel"
    />

    <div class="centre" @pointerdown="closeOverlaidPanels" @focusin="closeOverlaidPanels">
      <main id="work-area" class="panel work" :aria-label="t('regions.workArea')">
        <slot name="work" />
      </main>
      <PaneDivider
        v-model="panels.lower"
        orientation="horizontal"
        panel-after
        :min="SMALLEST_HEIGHT"
        :max="tallest"
        :label="t('regions.lowerPanel')"
        controls="lower-panel"
      />
      <section
        v-show="!panels.lower.collapsed"
        id="lower-panel"
        class="panel lower"
        :aria-label="t('regions.lowerPanel')"
        :style="{ height: lowerHeight + 'px' }"
      >
        <slot name="lower" />
      </section>
    </div>

    <PaneDivider
      v-model="panels.detail"
      orientation="vertical"
      panel-after
      :min="SMALLEST_WIDTH"
      :max="widest"
      :label="t('regions.detailPanel')"
      controls="detail-panel"
    />
    <aside
      v-show="!panels.detail.collapsed"
      id="detail-panel"
      class="panel side detail"
      :aria-label="t('regions.detailPanel')"
      :style="{ width: detailWidth + 'px' }"
    >
      <slot name="detail" />
    </aside>
  </div>
</template>

<style scoped>
.panels {
  flex: 1 1 0;
  min-height: 0;
  display: flex;
  position: relative;
}
.panel {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background: rgb(var(--v-theme-surface));
}
.side,
.lower {
  flex: none;
}
.centre {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.work {
  flex: 1 1 0;
  background: rgb(var(--v-theme-background));
}
.overlay .side {
  position: absolute;
  top: 0;
  bottom: 0;
  z-index: 4;
  max-width: 85vw;
  box-shadow: 0 0 12px rgba(0, 0, 0, 0.35);
}
.overlay .side.asset {
  left: 0;
}
.overlay .side.detail {
  right: 0;
}
</style>
