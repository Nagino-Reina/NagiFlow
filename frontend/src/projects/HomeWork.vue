<script setup lang="ts">
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { useQuery } from '@pinia/colada'

import { listProjects } from '@/api'
import { errorMessage } from '@/data/errors'
import { usePreferencesStore } from '@/stores/preferences'

import { useNewProject } from './create'
import { lastOpened } from './opened'

/** Leads on to the project that was open last; with none, says what to do. */
const i18n = useI18n()
const { t } = i18n
const router = useRouter()
const preferences = usePreferencesStore()
const newProject = useNewProject()

const projects = useQuery({
  key: ['projects'],
  query: async () => (await listProjects()).data.items,
})
const last = computed(() =>
  lastOpened(
    preferences.openedProjects,
    (projects.data.value ?? []).map((project) => project.id),
  ),
)

watch(
  last,
  (id) => {
    if (id !== null) void router.replace({ name: 'project', params: { id } })
  },
  { immediate: true },
)
</script>

<template>
  <v-progress-linear v-if="projects.isLoading.value" indeterminate />
  <v-alert v-if="projects.error.value" type="error" variant="tonal" class="ma-4">
    {{ errorMessage(projects.error.value, i18n) }}
  </v-alert>
  <v-empty-state
    v-else-if="projects.data.value?.length === 0"
    :title="t('projects.none')"
    :text="t('projects.noneHint')"
  >
    <template #actions>
      <v-btn class="text-none" color="primary" variant="flat" @click="newProject">
        {{ t('projects.new') }}
      </v-btn>
    </template>
  </v-empty-state>
  <v-empty-state
    v-else-if="projects.data.value && last === null"
    :title="t('projects.choose')"
    :text="t('projects.chooseHint')"
  />
</template>
