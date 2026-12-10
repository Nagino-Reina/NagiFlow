<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import { errorMessage } from '@/data/errors'
import { useHighlightStore } from '@/stores/highlight'

import { KIND_ICONS } from './kinds'
import { useSources } from './links'

/** The assets an asset was made from, each with what it was used as. */
const props = defineProps<{ assetId: string }>()

const i18n = useI18n()
const { t, te } = i18n
const highlight = useHighlightStore()
const sources = useSources(() => props.assetId)

const roleName = (role: string) => (te(`roles.${role}`) ? t(`roles.${role}`) : role)
</script>

<template>
  <v-progress-linear v-if="sources.isLoading.value" indeterminate />
  <p v-if="sources.error.value" class="text-body-small text-error">
    {{ errorMessage(sources.error.value, i18n) }}
  </p>
  <p v-else-if="sources.data.value?.length === 0" class="text-body-small text-medium-emphasis">
    {{ t('sources.none') }}
  </p>
  <v-list v-else class="pa-0">
    <v-list-item
      v-for="source in sources.data.value ?? []"
      :key="`${source.role}/${source.asset.id}`"
      class="px-0"
      :prepend-icon="KIND_ICONS[source.asset.kind]"
      :title="source.asset.name"
      :subtitle="
        source.purged
          ? t('sources.purged', { role: roleName(source.role) })
          : roleName(source.role)
      "
      :disabled="source.purged || source.asset.removed_at !== null"
      @click="highlight.set([source.asset.id])"
    />
  </v-list>
</template>
