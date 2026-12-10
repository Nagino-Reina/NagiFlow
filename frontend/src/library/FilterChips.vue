<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { listGroups } from '@/api'
import { useLibraryStore } from '@/stores/library'

/** Each filter that is on, with a way to take it off. */
const { t } = useI18n()
const library = useLibraryStore()

const groups = useQuery({ key: ['groups'], query: async () => (await listGroups()).data.items })
const group = computed(() =>
  (groups.data.value ?? []).find((candidate) => candidate.id === library.groupId),
)
</script>

<template>
  <div v-if="library.filtered" class="d-flex flex-wrap ga-1" :aria-label="t('filter.active')">
    <v-chip v-if="library.kind" size="small" closable @click:close="library.kind = null">
      {{ t(`kinds.${library.kind}`) }}
    </v-chip>
    <v-chip
      v-for="tag in library.tags"
      :key="tag"
      size="small"
      closable
      @click:close="library.toggleTag(tag)"
    >
      {{ tag }}
    </v-chip>
    <v-chip v-if="library.groupId" size="small" closable @click:close="library.groupId = null">
      {{ group?.name ?? t('groups.title') }}
    </v-chip>
  </div>
</template>
