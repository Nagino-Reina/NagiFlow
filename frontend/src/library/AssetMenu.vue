<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { mdiChevronRight } from '@mdi/js'

import type { Asset } from '@/api'
import GroupTicks from '@/groups/GroupTicks.vue'
import { useMessages } from '@/stores/messages'

import { exportAssets, useAssetChange, useAssetRemoval } from './actions'
import { setChange, sharedSet } from './shared'

/** The menu of a row of assets; it acts on every asset it is given. */
const props = defineProps<{
  assets: Asset[]
  at: HTMLElement | [number, number] | null
}>()
const open = defineModel<boolean>({ required: true })

const { t } = useI18n()
const { fail } = useMessages()
const change = useAssetChange()
const remove = useAssetRemoval()

const groups = computed(() => sharedSet(props.assets.map((asset) => asset.group_ids)))
const exportable = computed(
  () => props.assets.length > 0 && props.assets.every((asset) => !asset.missing),
)

async function setGroups(ids: string[]) {
  const { add, remove: taken } = setChange({ all: groups.value.all, some: [] }, ids)
  try {
    await change(props.assets, { add_group_ids: add, remove_group_ids: taken })
  } catch (failure) {
    fail(failure)
  }
}
</script>

<template>
  <v-menu v-model="open" :target="at ?? undefined" location="bottom start">
    <v-list>
      <v-list-item :title="t('assets.addToGroup')" :append-icon="mdiChevronRight">
        <v-menu activator="parent" location="end" :close-on-content-click="false">
          <GroupTicks :model-value="groups.all" @update:model-value="setGroups" />
        </v-menu>
      </v-list-item>
      <v-list-item
        :title="t('assets.export')"
        :disabled="!exportable"
        @click="exportAssets(assets)"
      />
      <v-list-item :title="t('common.remove')" @click="remove(assets)" />
    </v-list>
  </v-menu>
</template>
