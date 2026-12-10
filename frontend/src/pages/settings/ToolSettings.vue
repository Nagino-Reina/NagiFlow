<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { getAbout } from '@/api'
import { errorMessage } from '@/data/errors'

import DataFolderWarnings from './DataFolderWarnings.vue'
import RemovalSettings from './RemovalSettings.vue'

const i18n = useI18n()
const { t } = i18n

const about = useQuery({
  key: ['about'],
  query: async () => (await getAbout()).data,
})
</script>

<template>
  <DataFolderWarnings />
  <RemovalSettings class="mb-8" />
  <h2 class="text-title-medium mb-2">{{ t('settings.tool.about') }}</h2>
  <v-progress-linear v-if="about.isLoading.value" indeterminate />
  <v-alert v-if="about.error.value" type="error" variant="tonal" class="mb-4">
    {{ errorMessage(about.error.value, i18n) }}
  </v-alert>
  <v-table v-if="about.data.value" class="about">
    <tbody>
      <tr>
        <th scope="row">{{ t('settings.tool.name') }}</th>
        <td>{{ about.data.value.name }}</td>
      </tr>
      <tr>
        <th scope="row">{{ t('settings.tool.version') }}</th>
        <td>{{ about.data.value.version }}</td>
      </tr>
    </tbody>
  </v-table>
</template>

<style scoped>
.about {
  max-width: 480px;
}
</style>
