<script setup lang="ts">
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from 'vuetify'
import { mdiCog } from '@mdi/js'

import { usePreferencesStore } from '@/stores/preferences'

import ProjectMenu from '@/projects/ProjectMenu.vue'

import ConfirmDialog from './ConfirmDialog.vue'
import ConnectionBanner from './ConnectionBanner.vue'
import MessageQueue from './MessageQueue.vue'
import NameDialog from './NameDialog.vue'
import StatusBar from './StatusBar.vue'
import UndoButtons from './UndoButtons.vue'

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
      <ProjectMenu />
      <v-spacer />
      <UndoButtons />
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

    <MessageQueue />
    <ConfirmDialog />
    <NameDialog />
  </v-app>
</template>

<style scoped>
.below-menu {
  display: flex;
  flex-direction: column;
  height: 100vh;
}
</style>
