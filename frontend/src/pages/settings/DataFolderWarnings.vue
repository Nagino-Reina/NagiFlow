<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { getSettings } from '@/api'

/** Warns when the data folder is somewhere a database should not be. */
const { t, te } = useI18n()

const settings = useQuery({ key: ['settings'], query: async () => (await getSettings()).data })

const warningText = (code: string) =>
  te(`settings.tool.warnings.${code}`) ? t(`settings.tool.warnings.${code}`) : code
</script>

<template>
  <v-alert
    v-for="code in settings.data.value?.warnings ?? []"
    :key="code"
    type="warning"
    variant="tonal"
    class="mb-4"
  >
    {{ warningText(code) }}
  </v-alert>
</template>
