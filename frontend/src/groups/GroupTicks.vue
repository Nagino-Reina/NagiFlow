<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { createGroup, listGroups } from '@/api'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'

/** The groups something is in, as a list to tick, with a field that makes a
 * new group and puts the thing in it. */
const ids = defineModel<string[]>({ required: true })

const i18n = useI18n()
const { t } = i18n
const refresh = useRefresh()

const groups = useQuery({ key: ['groups'], query: async () => (await listGroups()).data.items })

const name = ref('')
const error = ref('')

function toggle(id: string) {
  ids.value = ids.value.includes(id)
    ? ids.value.filter((other) => other !== id)
    : [...ids.value, id]
}

async function create() {
  const given = name.value.trim()
  if (!given) return
  try {
    const group = (await createGroup({ body: { name: given } })).data
    name.value = ''
    error.value = ''
    refresh('groups')
    ids.value = [...ids.value, group.id]
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}
</script>

<template>
  <v-sheet min-width="240" max-width="320">
    <v-list v-if="groups.data.value?.length" max-height="40vh" class="overflow-y-auto">
      <v-list-item
        v-for="group in groups.data.value"
        :key="group.id"
        :title="group.name"
        @click="toggle(group.id)"
      >
        <template #prepend>
          <v-checkbox-btn :model-value="ids.includes(group.id)" tabindex="-1" readonly />
        </template>
      </v-list-item>
    </v-list>
    <v-text-field
      v-model="name"
      class="ma-2"
      :label="t('groups.new')"
      :error-messages="error"
      hide-details="auto"
      maxlength="200"
      @keydown.enter="create"
      @update:model-value="error = ''"
    />
  </v-sheet>
</template>
