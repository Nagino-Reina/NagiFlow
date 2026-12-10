<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { useQuery } from '@pinia/colada'
import { mdiMenuDown, mdiPlus } from '@mdi/js'

import { listGroups, listProjects, listRemovedItems, type Project } from '@/api'
import { usePreferencesStore } from '@/stores/preferences'

import { useNewProject } from './create'
import { useProjectId } from './current'
import { byLastOpened } from './opened'
import ProjectRow from './ProjectRow.vue'

/** From how many projects the menu offers a search: more than fit without scrolling. */
const SEARCH_FROM = 10

const { t } = useI18n()
const router = useRouter()
const preferences = usePreferencesStore()
const projectId = useProjectId()
const newProject = useNewProject()

const open = ref(false)
const search = ref('')
const groupId = ref<string | null>(null)

const projects = useQuery({
  key: ['projects'],
  query: async () => (await listProjects()).data.items,
})
const groups = useQuery({ key: ['groups'], query: async () => (await listGroups()).data.items })
const removed = useQuery({
  key: ['removed-items'],
  query: async () => (await listRemovedItems()).data,
})

const all = computed(() => projects.data.value ?? [])
const current = computed(() => all.value.find((project) => project.id === projectId.value))
const groupsInUse = computed(() =>
  (groups.data.value ?? []).filter((group) => group.project_count > 0),
)
const repeatedNames = computed(() => {
  const seen = new Set<string>()
  const repeated = new Set<string>()
  for (const { name } of all.value) (seen.has(name) ? repeated : seen).add(name)
  return repeated
})
const listed = computed(() => {
  const part = search.value.trim().toLowerCase()
  const matching = all.value.filter(
    (project) =>
      project.name.toLowerCase().includes(part) &&
      (groupId.value === null || project.group_ids.includes(groupId.value)),
  )
  return byLastOpened(matching, preferences.openedProjects)
})
const removedCount = computed(() => removed.data.value?.items.length ?? 0)

function openProject(project: Project) {
  open.value = false
  void router.push({ name: 'project', params: { id: project.id } })
}

function afterRemoval(project: Project) {
  if (project.id === projectId.value) void router.push({ name: 'home' })
}

function create() {
  open.value = false
  void newProject()
}
</script>

<template>
  <v-menu v-model="open" :close-on-content-click="false" location="bottom start">
    <template #activator="{ props: activator }">
      <v-btn v-bind="activator" class="text-none ml-1 project-name" :append-icon="mdiMenuDown">
        <span class="text-truncate">{{ current?.name ?? t('projects.choose') }}</span>
      </v-btn>
    </template>
    <v-sheet min-width="320" max-width="440" :aria-label="t('projects.title')">
      <div v-if="all.length >= SEARCH_FROM || groupsInUse.length > 0" class="d-flex ga-2 pa-2">
        <v-text-field
          v-if="all.length >= SEARCH_FROM"
          v-model="search"
          :placeholder="t('projects.search')"
          :aria-label="t('projects.search')"
          autofocus
          clearable
          hide-details
        />
        <v-select
          v-if="groupsInUse.length > 0"
          v-model="groupId"
          :items="groupsInUse"
          item-title="name"
          item-value="id"
          :placeholder="t('groups.filter')"
          :aria-label="t('groups.filter')"
          clearable
          hide-details
        />
      </div>
      <v-progress-linear v-if="projects.isLoading.value" indeterminate />
      <v-list v-if="listed.length > 0" max-height="50vh" class="overflow-y-auto">
        <ProjectRow
          v-for="project in listed"
          :key="project.id"
          :project="project"
          :current="project.id === projectId"
          :dated="repeatedNames.has(project.name)"
          @open="openProject(project)"
          @removed="afterRemoval(project)"
        />
      </v-list>
      <p v-else-if="all.length > 0" class="pa-3 text-body-small">{{ t('projects.noMatch') }}</p>
      <v-divider v-if="all.length > 0" />
      <v-list>
        <v-list-item :prepend-icon="mdiPlus" :title="t('projects.newEllipsis')" @click="create" />
        <v-list-item
          v-if="removedCount > 0"
          :title="t('removed.entry', { count: removedCount })"
          :to="{ name: 'removed' }"
          @click="open = false"
        />
      </v-list>
    </v-sheet>
  </v-menu>
</template>

<style scoped>
.project-name {
  max-width: 40vw;
}
</style>
