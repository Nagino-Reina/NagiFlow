<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { mdiDotsHorizontal } from '@mdi/js'

import { deleteGroup, updateGroup, type Group } from '@/api'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'
import { useMessages } from '@/stores/messages'

/** A group in the filter: ticking it filters by it, and its menu renames or
 * deletes it. */
const props = defineProps<{ group: Group; chosen: boolean }>()
const emit = defineEmits<{ toggle: []; deleted: [] }>()

const i18n = useI18n()
const { t } = i18n
const { say, fail } = useMessages()
const refresh = useRefresh()

const renaming = ref(false)
const name = ref('')
const error = ref('')

function startRenaming() {
  name.value = props.group.name
  error.value = ''
  renaming.value = true
}

async function rename() {
  if (!renaming.value) return
  const given = name.value.trim()
  if (!given || given === props.group.name) {
    renaming.value = false
    return
  }
  try {
    await updateGroup({ path: { id: props.group.id }, body: { name: given } })
    renaming.value = false
    refresh('groups', 'actions')
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}

async function remove() {
  try {
    await deleteGroup({ path: { id: props.group.id } })
    emit('deleted')
    refresh('groups', 'assets', 'projects', 'actions')
    say(t('groups.deleted', { name: props.group.name }))
  } catch (failure) {
    fail(failure)
  }
}
</script>

<template>
  <v-list-item v-if="renaming">
    <v-text-field
      v-model="name"
      :aria-label="t('groups.name')"
      :error-messages="error"
      autofocus
      hide-details="auto"
      maxlength="200"
      @keydown.enter="rename"
      @keydown.esc.stop="renaming = false"
      @blur="rename"
      @update:model-value="error = ''"
    />
  </v-list-item>
  <v-list-item v-else :title="group.name" @click="emit('toggle')">
    <template #prepend>
      <v-checkbox-btn :model-value="chosen" tabindex="-1" readonly />
    </template>
    <template #append>
      <v-menu location="end">
        <template #activator="{ props: more }">
          <v-btn
            v-bind="more"
            :icon="mdiDotsHorizontal"
            size="x-small"
            variant="text"
            :aria-label="t('common.moreFor', { name: group.name })"
            @click.stop
          />
        </template>
        <v-list>
          <v-list-item :title="t('common.rename')" @click="startRenaming" />
          <v-list-item :title="t('common.delete')" @click="remove" />
        </v-list>
      </v-menu>
    </template>
  </v-list-item>
</template>
