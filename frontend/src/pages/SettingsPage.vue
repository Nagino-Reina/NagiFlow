<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { mdiArrowLeft } from '@mdi/js'

import { lastWorkAddress } from '@/router'

import NotFoundPage from './NotFoundPage.vue'
import AppearanceSettings from './settings/AppearanceSettings.vue'
import ToolSettings from './settings/ToolSettings.vue'

const sections = { tool: ToolSettings, appearance: AppearanceSettings } as const
type SectionName = keyof typeof sections

const { t } = useI18n()
const route = useRoute()
const section = computed<SectionName | null>(() => {
  const name = route.params.section
  return typeof name === 'string' && name in sections ? (name as SectionName) : null
})
</script>

<template>
  <NotFoundPage v-if="section === null" />
  <div v-else class="settings">
    <nav class="sections" :aria-label="t('settings.title')">
      <v-btn
        class="text-none ma-2"
        variant="text"
        :prepend-icon="mdiArrowLeft"
        :to="lastWorkAddress"
      >
        {{ t('settings.back') }}
      </v-btn>
      <v-list nav>
        <v-list-item
          v-for="name in Object.keys(sections)"
          :key="name"
          :title="t(`settings.sections.${name}`)"
          :to="{ name: 'settings', params: { section: name } }"
        />
      </v-list>
    </nav>
    <main class="pa-6 content">
      <h1 class="text-title-large mb-4">{{ t(`settings.sections.${section}`) }}</h1>
      <component :is="sections[section]" />
    </main>
  </div>
</template>

<style scoped>
.settings {
  flex: 1 1 0;
  min-height: 0;
  display: flex;
}
.sections {
  flex: none;
  width: 220px;
  border-right: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  overflow-y: auto;
}
.content {
  flex: 1 1 0;
  min-width: 0;
  overflow-y: auto;
}
</style>
