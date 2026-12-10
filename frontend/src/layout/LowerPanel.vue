<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'

import HistoryList from '@/history/HistoryList.vue'

/** The tabs of the lower panel. */
const { t } = useI18n()
const tab = ref('history')
</script>

<template>
  <v-tabs v-model="tab" class="tabs" height="36">
    <v-tab value="history" class="text-none">{{ t('history.title') }}</v-tab>
  </v-tabs>
  <v-divider />
  <HistoryList v-if="tab === 'history'" />
</template>

<style scoped>
.tabs {
  flex: none;
}
</style>
