<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'
import { mdiCheck, mdiDotsHorizontal, mdiMenuDown, mdiPlus } from '@mdi/js'

import {
  createCharacter,
  deleteCharacter,
  getCharacter,
  listCharacters,
  listRemovedItems,
  restoreCharacter,
  updateCharacter,
  type Character,
} from '@/api'
import { useRefresh } from '@/data/refresh'
import { useRemovalMessage } from '@/data/removal'
import { useProjectId } from '@/projects/current'
import { useDialogsStore } from '@/stores/dialogs'
import { useLibraryStore } from '@/stores/library'
import { useMessages } from '@/stores/messages'

/** Names every place assets belong to and chooses the one the panel lists. */
const { t } = useI18n()
const library = useLibraryStore()
const projectId = useProjectId()
const dialogs = useDialogsStore()
const { fail } = useMessages()
const refresh = useRefresh()
const reportRemoval = useRemovalMessage()

const open = ref(false)

const characters = useQuery({
  key: ['characters'],
  query: async () => (await listCharacters()).data.items,
})
const removed = useQuery({
  key: ['removed-items'],
  query: async () => (await listRemovedItems()).data,
})
const removedCount = computed(() => removed.data.value?.items.length ?? 0)

const chosenCharacter = computed(() =>
  (characters.data.value ?? []).find((character) => character.id === library.choice),
)
const inProject = computed(() => library.choice === 'here' && projectId.value !== null)
const inGlobal = computed(() => !chosenCharacter.value && !inProject.value)
const label = computed(() => {
  if (chosenCharacter.value) return chosenCharacter.value.name
  return inProject.value ? t('scope.project') : t('scope.global')
})

// A character removed elsewhere no longer names a place to list.
watch(
  () => characters.data.value,
  (listed) => {
    const isCharacter = library.choice !== 'here' && library.choice !== 'global'
    if (listed && isCharacter && !chosenCharacter.value) library.choice = 'here'
  },
)

function choose(choice: string) {
  library.choice = choice
  open.value = false
}

async function create() {
  open.value = false
  const name = await dialogs.askName({
    title: t('characters.new'),
    label: t('characters.name'),
    action: t('common.create'),
  })
  if (name === null) return
  try {
    const character = (await createCharacter({ body: { name } })).data
    refresh('characters')
    library.choice = character.id
  } catch (failure) {
    fail(failure)
  }
}

async function rename(character: Character) {
  open.value = false
  const name = await dialogs.askName({
    title: t('characters.rename', { name: character.name }),
    label: t('characters.name'),
    action: t('common.rename'),
    initial: character.name,
  })
  if (name === null || name === character.name) return
  try {
    await updateCharacter({ path: { id: character.id }, body: { name } })
    refresh('characters', 'actions')
  } catch (failure) {
    fail(failure)
  }
}

async function remove(character: Character) {
  const { id } = character
  try {
    await deleteCharacter({ path: { id } })
    const gone = (await getCharacter({ path: { id } })).data
    if (library.choice === id) library.choice = 'here'
    refresh('characters', 'assets', 'removed-items', 'actions')
    reportRemoval(character.name, gone.deletes_at, async () => {
      try {
        await restoreCharacter({ path: { id } })
      } catch (failure) {
        fail(failure)
      }
      refresh('characters', 'assets', 'removed-items', 'actions')
    })
  } catch (failure) {
    fail(failure)
  }
}
</script>

<template>
  <v-menu v-model="open" :close-on-content-click="false" location="bottom start">
    <template #activator="{ props: activator }">
      <v-btn
        v-bind="activator"
        class="text-none justify-space-between"
        variant="outlined"
        block
        :append-icon="mdiMenuDown"
        :aria-label="t('scope.label', { scope: label })"
      >
        <span class="text-truncate">{{ label }}</span>
      </v-btn>
    </template>
    <v-list min-width="240" max-width="360" max-height="70vh" class="overflow-y-auto">
      <v-list-item
        v-if="projectId !== null"
        :title="t('scope.project')"
        :prepend-icon="inProject ? mdiCheck : ''"
        @click="choose('here')"
      />
      <v-list-item
        :title="t('scope.global')"
        :prepend-icon="inGlobal ? mdiCheck : ''"
        @click="choose('global')"
      />
      <v-list-subheader>{{ t('characters.title') }}</v-list-subheader>
      <v-list-item
        v-for="character in characters.data.value ?? []"
        :key="character.id"
        :title="character.name"
        :prepend-icon="library.choice === character.id ? mdiCheck : ''"
        @click="choose(character.id)"
      >
        <template #append>
          <v-menu location="end">
            <template #activator="{ props: more }">
              <v-btn
                v-bind="more"
                :icon="mdiDotsHorizontal"
                size="x-small"
                variant="text"
                :aria-label="t('common.moreFor', { name: character.name })"
                @click.stop
              />
            </template>
            <v-list>
              <v-list-item :title="t('common.rename')" @click="rename(character)" />
              <v-list-item :title="t('common.remove')" @click="remove(character)" />
            </v-list>
          </v-menu>
        </template>
      </v-list-item>
      <v-list-item :prepend-icon="mdiPlus" :title="t('characters.newEllipsis')" @click="create" />
      <template v-if="removedCount > 0">
        <v-divider />
        <v-list-item
          :title="t('removed.entry', { count: removedCount })"
          :to="{ name: 'removed' }"
          @click="open = false"
        />
      </template>
    </v-list>
  </v-menu>
</template>
