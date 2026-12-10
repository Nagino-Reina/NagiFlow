<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'
import { mdiFilterVariant } from '@mdi/js'

import { listGroups, listTags } from '@/api'
import { useLibraryStore } from '@/stores/library'

import GroupFilterRow from './GroupFilterRow.vue'
import { KIND_ICONS, OFFERED_KINDS } from './kinds'

/** The kinds, tags and groups to narrow the list by, in a menu over the list. */
const { t } = useI18n()
const library = useLibraryStore()

const tags = useQuery({ key: ['tags'], query: async () => (await listTags()).data.items })
const groups = useQuery({ key: ['groups'], query: async () => (await listGroups()).data.items })
</script>

<template>
  <v-menu :close-on-content-click="false" location="bottom end">
    <template #activator="{ props: activator }">
      <v-btn
        v-bind="activator"
        :icon="mdiFilterVariant"
        size="small"
        variant="text"
        :color="library.filtered ? 'primary' : undefined"
        :title="t('filter.title')"
        :aria-label="t('filter.title')"
      />
    </template>
    <v-list min-width="240" max-width="340" max-height="70vh" class="overflow-y-auto">
      <v-list-subheader>{{ t('filter.kinds') }}</v-list-subheader>
      <v-list-item
        v-for="kind in OFFERED_KINDS"
        :key="kind"
        :title="t(`kinds.${kind}`)"
        :append-icon="KIND_ICONS[kind]"
        @click="library.kind = library.kind === kind ? null : kind"
      >
        <template #prepend>
          <v-checkbox-btn :model-value="library.kind === kind" tabindex="-1" readonly />
        </template>
      </v-list-item>

      <template v-if="tags.data.value?.length">
        <v-list-subheader>{{ t('tags.title') }}</v-list-subheader>
        <v-list-item
          v-for="tag in tags.data.value"
          :key="tag.name"
          :title="tag.name"
          @click="library.toggleTag(tag.name)"
        >
          <template #prepend>
            <v-checkbox-btn :model-value="library.tags.includes(tag.name)" tabindex="-1" readonly />
          </template>
          <template #append>
            <span class="text-body-small text-medium-emphasis">{{ tag.asset_count }}</span>
          </template>
        </v-list-item>
      </template>

      <template v-if="groups.data.value?.length">
        <v-list-subheader>{{ t('groups.title') }}</v-list-subheader>
        <GroupFilterRow
          v-for="group in groups.data.value"
          :key="group.id"
          :group="group"
          :chosen="library.groupId === group.id"
          @toggle="library.groupId = library.groupId === group.id ? null : group.id"
          @deleted="library.groupId = library.groupId === group.id ? null : library.groupId"
        />
      </template>
    </v-list>
  </v-menu>
</template>
