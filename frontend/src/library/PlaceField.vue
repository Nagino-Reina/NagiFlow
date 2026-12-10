<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { listCharacters, listProjects } from '@/api'
import { errorMessage } from '@/data/errors'
import { useProjectId } from '@/projects/current'

import { placeFromKey, placeKey, type Place } from './scope'

/** Where the assets shown belong: the open project, global, or a character. */
const props = defineProps<{
  /** The places the assets are in. */
  places: Place[]
  save: (place: Place) => Promise<unknown>
}>()

const i18n = useI18n()
const { t } = i18n
const projectId = useProjectId()
const error = ref('')

const projects = useQuery({
  key: ['projects'],
  query: async () => (await listProjects()).data.items,
})
const characters = useQuery({
  key: ['characters'],
  query: async () => (await listCharacters()).data.items,
})

const keys = computed(() => [...new Set(props.places.map(placeKey))])
const several = computed(() => keys.value.length > 1)

const items = computed(() => {
  const here = projectId.value
  const otherProjects = props.places.flatMap((place) =>
    place.scope === 'project' && place.project_id !== here ? [place.project_id] : [],
  )
  const projectName = (id: string) =>
    (projects.data.value ?? []).find((project) => project.id === id)?.name ?? t('scope.otherProject')
  return [
    ...(here === null
      ? []
      : [{ value: placeKey({ scope: 'project', project_id: here }), title: t('scope.project') }]),
    ...[...new Set(otherProjects)].map((id) => ({
      value: placeKey({ scope: 'project', project_id: id }),
      title: t('scope.projectNamed', { name: projectName(id) }),
    })),
    { value: 'global', title: t('scope.global') },
    ...(characters.data.value ?? []).map((character) => ({
      value: placeKey({ scope: 'character', character_id: character.id }),
      title: t('scope.characterNamed', { name: character.name }),
    })),
  ]
})

async function choose(key: string | null) {
  if (key === null || (!several.value && key === keys.value[0])) return
  try {
    await props.save(placeFromKey(key))
    error.value = ''
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}
</script>

<template>
  <v-select
    :model-value="several ? null : (keys[0] ?? null)"
    :items="items"
    :label="t('detail.belongsTo')"
    :placeholder="several ? t('detail.severalValues') : undefined"
    :persistent-placeholder="several"
    :error-messages="error"
    hide-details="auto"
    @update:model-value="choose"
  />
</template>
