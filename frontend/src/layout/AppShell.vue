<script setup lang="ts">
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from 'vuetify'
import { mdiCog } from '@mdi/js'

import { usePreferencesStore } from '@/stores/preferences'

import ConnectionBanner from './ConnectionBanner.vue'
import StatusBar from './StatusBar.vue'

const { t } = useI18n()
const preferences = usePreferencesStore()
const theme = useTheme()

watch(
  () => preferences.appearance,
  (appearance) => theme.change(appearance),
  { immediate: true },
)
</script>

<template>
  <v-app>
    <v-app-bar flat border="b" :aria-label="t('regions.mainMenu')">
      <v-btn class="text-none ml-1" :to="{ name: 'home' }">{{ t('mainMenu.projects') }}</v-btn>
      <v-spacer />
      <v-btn
        :icon="mdiCog"
        size="small"
        :to="{ name: 'settings', params: { section: 'tool' } }"
        :title="t('mainMenu.settings')"
        :aria-label="t('mainMenu.settings')"
      />
    </v-app-bar>

    <StatusBar />

    <v-main tag="div" class="below-menu">
      <ConnectionBanner />
      <router-view />
    </v-main>
  </v-app>
</template>

<style scoped>
.below-menu {
  display: flex;
  flex-direction: column;
  height: 100vh;
}
</style>
