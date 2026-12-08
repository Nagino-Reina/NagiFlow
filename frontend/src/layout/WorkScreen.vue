<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import PanelLayout from './PanelLayout.vue'

const { t } = useI18n()
const regions = [
  { slot: 'assets', name: 'regions.assetPanel' },
  { slot: 'work', name: 'regions.workArea' },
  { slot: 'lower', name: 'regions.lowerPanel' },
  { slot: 'detail', name: 'regions.detailPanel' },
] as const
</script>

<template>
  <PanelLayout>
    <template v-for="region in regions" :key="region.slot" #[region.slot]>
      <router-view v-slot="{ Component }" :name="region.slot">
        <component :is="Component" v-if="Component" />
        <p v-else class="unused text-body-small" aria-hidden="true">{{ t(region.name) }}</p>
      </router-view>
    </template>
  </PanelLayout>
</template>

<style scoped>
.unused {
  margin: 12px;
  color: rgba(var(--v-theme-on-surface), var(--v-medium-emphasis-opacity));
}
</style>
