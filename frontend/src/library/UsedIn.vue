<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import { errorMessage } from '@/data/errors'

import { useUses } from './links'

/** The projects that use an asset, and as what. */
const props = defineProps<{ assetId: string }>()

const i18n = useI18n()
const { t, te } = i18n
const uses = useUses(() => props.assetId)

const useName = (as: string) => (te(`uses.${as}`) ? t(`uses.${as}`) : as)
</script>

<template>
  <v-progress-linear v-if="uses.isLoading.value" indeterminate />
  <p v-if="uses.error.value" class="text-body-small text-error">
    {{ errorMessage(uses.error.value, i18n) }}
  </p>
  <p v-else-if="uses.data.value?.length === 0" class="text-body-small text-medium-emphasis">
    {{ t('uses.none') }}
  </p>
  <v-list v-else class="pa-0">
    <v-list-item
      v-for="(use, index) in uses.data.value ?? []"
      :key="index"
      class="px-0"
      :title="use.project?.name ?? t('uses.outsideProjects')"
      :subtitle="useName(use.as)"
      :to="use.project ? { name: 'project', params: { id: use.project.id } } : undefined"
    />
  </v-list>
</template>
