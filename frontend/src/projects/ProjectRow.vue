<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { mdiCheck, mdiChevronRight, mdiDotsHorizontal } from '@mdi/js'

import { deleteProject, getProject, restoreProject, updateProject, type Project } from '@/api'
import { DATE } from '@/data/dates'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'
import { useRemovalMessage } from '@/data/removal'
import GroupTicks from '@/groups/GroupTicks.vue'
import { useMessages } from '@/stores/messages'

const props = defineProps<{
  project: Project
  /** The project that is open. */
  current: boolean
  /** Another project has the same name, so the date tells them apart. */
  dated: boolean
}>()
const emit = defineEmits<{ open: []; removed: [] }>()

const i18n = useI18n()
const { t, d } = i18n
const { fail } = useMessages()
const refresh = useRefresh()
const reportRemoval = useRemovalMessage()

const renaming = ref(false)
const name = ref('')
const error = ref('')

function startRenaming() {
  name.value = props.project.name
  error.value = ''
  renaming.value = true
}

async function rename() {
  if (!renaming.value) return
  const given = name.value.trim()
  if (!given || given === props.project.name) {
    renaming.value = false
    return
  }
  try {
    await updateProject({ path: { id: props.project.id }, body: { name: given } })
    renaming.value = false
    refresh('projects')
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}

async function setGroups(ids: string[]) {
  try {
    await updateProject({ path: { id: props.project.id }, body: { group_ids: ids } })
    refresh('projects', 'groups')
  } catch (failure) {
    fail(failure)
  }
}

async function remove() {
  const { id, name: removedName } = props.project
  try {
    await deleteProject({ path: { id } })
    const removed = (await getProject({ path: { id } })).data
    refresh('projects', 'removed-items')
    reportRemoval(removedName, removed.deletes_at, async () => {
      await restoreProject({ path: { id } })
      refresh('projects', 'removed-items')
    })
    emit('removed')
  } catch (failure) {
    fail(failure)
  }
}
</script>

<template>
  <v-list-item v-if="renaming">
    <v-text-field
      v-model="name"
      :aria-label="t('projects.name')"
      :error-messages="error"
      autofocus
      hide-details="auto"
      maxlength="200"
      @keydown.enter="rename"
      @keydown.esc.stop="renaming = false"
      @blur="rename"
    />
  </v-list-item>
  <v-list-item
    v-else
    :title="project.name"
    :subtitle="dated ? d(new Date(project.created_at), DATE) : undefined"
    :active="current"
    @click="emit('open')"
  >
    <template #prepend>
      <v-icon :icon="current ? mdiCheck : ''" size="small" class="mr-n4" />
    </template>
    <template #append>
      <v-menu location="end">
        <template #activator="{ props: more }">
          <v-btn
            v-bind="more"
            :icon="mdiDotsHorizontal"
            size="x-small"
            variant="text"
            :aria-label="t('common.moreFor', { name: project.name })"
            @click.stop
          />
        </template>
        <v-list>
          <v-list-item :title="t('common.rename')" @click="startRenaming" />
          <v-list-item :title="t('groups.title')" :append-icon="mdiChevronRight">
            <v-menu activator="parent" location="end" :close-on-content-click="false">
              <GroupTicks :model-value="project.group_ids" @update:model-value="setGroups" />
            </v-menu>
          </v-list-item>
          <v-list-item :title="t('common.remove')" @click="remove" />
        </v-list>
      </v-menu>
    </template>
  </v-list-item>
</template>
