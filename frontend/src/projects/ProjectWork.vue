<script setup lang="ts">
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { useQuery } from '@pinia/colada'

import { getProject, restoreProject } from '@/api'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'
import { useMessages } from '@/stores/messages'
import { usePreferencesStore } from '@/stores/preferences'

/** The work area of an open project. A project that was removed says so and
 * offers to restore it. */
const i18n = useI18n()
const { t } = i18n
const route = useRoute()
const preferences = usePreferencesStore()
const { fail } = useMessages()
const refresh = useRefresh()

const id = computed(() => String(route.params.id))
const project = useQuery({
  key: () => ['projects', id.value],
  query: async () => (await getProject({ path: { id: id.value } })).data,
})

watch(
  () => project.data.value,
  (opened) => {
    if (opened && opened.id === id.value && opened.removed_at === null) {
      preferences.projectOpened(opened.id)
    }
  },
  { immediate: true },
)

async function restore() {
  try {
    await restoreProject({ path: { id: id.value } })
    refresh('projects', 'removed-items')
  } catch (failure) {
    fail(failure)
  }
}
</script>

<template>
  <v-progress-linear v-if="project.isLoading.value" indeterminate />
  <v-empty-state
    v-if="project.error.value"
    :title="errorMessage(project.error.value, i18n)"
    :text="t('projects.chooseHint')"
  />
  <v-empty-state
    v-else-if="project.data.value?.removed_at"
    :title="t('projects.removed', { name: project.data.value.name })"
  >
    <template #actions>
      <v-btn class="text-none" color="primary" variant="flat" @click="restore">
        {{ t('common.restore') }}
      </v-btn>
    </template>
  </v-empty-state>
</template>
