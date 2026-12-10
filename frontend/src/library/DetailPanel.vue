<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { createGroup, listGroups, listTags } from '@/api'
import { errorMessage } from '@/data/errors'
import { useHighlightStore } from '@/stores/highlight'
import { usePreferencesStore } from '@/stores/preferences'

import { exportAssets, useAssetChange, useAssetRemoval } from './actions'
import ChipsField from './ChipsField.vue'
import FileFacts from './FileFacts.vue'
import { KIND_ICONS } from './kinds'
import LicenceField from './LicenceField.vue'
import { readAssets, useUses } from './links'
import MadeFrom from './MadeFrom.vue'
import PlaceField from './PlaceField.vue'
import { placeChange, placeOfAsset, type Place } from './scope'
import { sharedSet, sharedValue, type Change } from './shared'
import TextValue from './TextValue.vue'
import UsedIn from './UsedIn.vue'

/** Reads and changes the values of the highlighted assets, one or several. */
const i18n = useI18n()
const { t } = i18n
const highlight = useHighlightStore()
const preferences = usePreferencesStore()
const change = useAssetChange()
const remove = useAssetRemoval()

const read = useQuery({
  key: () => ['assets', 'highlighted', ...highlight.ids],
  query: () => readAssets(highlight.ids),
  enabled: () => highlight.ids.length > 0,
})
const assets = computed(() => (highlight.ids.length > 0 ? (read.data.value ?? []) : []))
const one = computed(() => (assets.value.length === 1 ? (assets.value[0] ?? null) : null))

// An asset removed or deleted elsewhere leaves the highlight.
watch(
  () => read.data.value,
  (found) => {
    if (!found || read.isLoading.value) return
    const kept = new Set(found.map((asset) => asset.id))
    highlight.drop(highlight.ids.filter((id) => !kept.has(id)))
  },
)

const tags = useQuery({ key: ['tags'], query: async () => (await listTags()).data.items })
const groups = useQuery({ key: ['groups'], query: async () => (await listGroups()).data.items })
const uses = useUses(() => one.value?.id ?? '')

const source = computed(() => sharedValue(assets.value.map((asset) => asset.source)))
const licence = computed(() => sharedValue(assets.value.map((asset) => asset.licence_id)))
const isProtected = computed(() => sharedValue(assets.value.map((asset) => asset.protected)))
const places = computed(() => assets.value.map(placeOfAsset))
const shownTags = computed(() => sharedSet(assets.value.map((asset) => asset.tags)))
const shownGroups = computed(() => {
  const names = new Map((groups.data.value ?? []).map((group) => [group.id, group.name]))
  const { all, some } = sharedSet(assets.value.map((asset) => asset.group_ids))
  const named = (ids: string[]) => ids.flatMap((id) => names.get(id) ?? [])
  return { all: named(all), some: named(some) }
})
const exportable = computed(
  () => assets.value.length > 0 && assets.value.every((asset) => !asset.missing),
)

const save = (values: Change) => change(assets.value, values)

async function saveGroups({ add, remove: taken }: { add: string[]; remove: string[] }) {
  const ids = new Map((groups.data.value ?? []).map((group) => [group.name, group.id]))
  const added: string[] = []
  for (const name of add) {
    added.push(ids.get(name) ?? (await createGroup({ body: { name } })).data.id)
  }
  await save({
    add_group_ids: added,
    remove_group_ids: taken.flatMap((name) => ids.get(name) ?? []),
  })
}

const protectedError = ref('')
async function toggleProtected() {
  try {
    await save({ protected: !(isProtected.value.value ?? false) })
    protectedError.value = ''
  } catch (failure) {
    protectedError.value = errorMessage(failure, i18n)
  }
}

const opened = ref<string[]>([])
watch(
  () => one.value?.id,
  () => (opened.value = one.value?.missing ? ['file'] : []),
)
watch(
  () => one.value?.missing,
  (missing) => {
    if (missing && !opened.value.includes('file')) opened.value = [...opened.value, 'file']
  },
)

const sourceField = ref<{ focus: () => void } | null>(null)
const caretAsked = ref(false)
watch(
  () => highlight.sourceAsked,
  () => {
    caretAsked.value = true
    preferences.panels.detail.collapsed = false
  },
)
watch([caretAsked, assets, sourceField], async () => {
  if (!caretAsked.value || assets.value.length === 0 || !sourceField.value) return
  caretAsked.value = false
  await nextTick()
  sourceField.value?.focus()
})
</script>

<template>
  <div class="detail">
    <v-progress-linear v-if="read.isLoading.value" indeterminate />
    <v-alert v-if="read.error.value" type="error" variant="tonal" class="ma-2">
      {{ errorMessage(read.error.value, i18n) }}
    </v-alert>

    <p v-if="highlight.ids.length === 0" class="pa-3 text-body-small text-medium-emphasis">
      {{ t('detail.nothing') }}
    </p>

    <template v-else-if="assets.length > 0">
      <div class="fields">
        <h2 class="heading text-title-small">
          <template v-if="one">
            <v-icon :icon="KIND_ICONS[one.kind]" size="small" />
            <span class="text-truncate">{{ one.name }}</span>
          </template>
          <span v-else>
            {{
              highlight.imported
                ? t('detail.imported', { count: assets.length })
                : t('detail.count', { count: assets.length })
            }}
          </span>
        </h2>

        <template v-if="one">
          <TextValue
            :key="`name/${one.id}`"
            :label="t('members.name')"
            :value="one.name"
            required
            :save="(name) => save({ name: name ?? undefined })"
          />
          <TextValue
            :key="`description/${one.id}`"
            :label="t('members.description')"
            :value="one.description"
            multiline
            :hint="one.protected ? t('detail.descriptionHint') : undefined"
            :save="(description) => save({ description })"
          />
        </template>

        <TextValue
          ref="sourceField"
          :label="t('members.source')"
          :value="source.value"
          :several="source.several"
          :save="(value) => save({ source: value })"
        />
        <LicenceField
          :value="licence.value"
          :several="licence.several"
          :save="(licenceId) => save({ licence_id: licenceId })"
        />
        <ChipsField
          :label="t('members.tags')"
          :shown="shownTags"
          :known="(tags.data.value ?? []).map((tag) => tag.name)"
          :save="({ add, remove: taken }) => save({ add_tags: add, remove_tags: taken })"
        />
        <ChipsField
          :label="t('members.group_ids')"
          :shown="shownGroups"
          :known="(groups.data.value ?? []).map((group) => group.name)"
          :save="saveGroups"
        />
        <v-checkbox
          :model-value="isProtected.value ?? false"
          :indeterminate="isProtected.several"
          :label="t('members.protected')"
          :error-messages="protectedError"
          hide-details="auto"
          @update:model-value="toggleProtected"
        />
        <PlaceField :places="places" :save="(place: Place) => save(placeChange(place))" />

        <v-expansion-panels v-if="one" v-model="opened" multiple variant="accordion" flat>
          <v-expansion-panel value="file" :title="t('file.title')">
            <v-expansion-panel-text><FileFacts :asset="one" /></v-expansion-panel-text>
          </v-expansion-panel>
          <v-expansion-panel value="sources" :title="t('sources.title')">
            <v-expansion-panel-text><MadeFrom :asset-id="one.id" /></v-expansion-panel-text>
          </v-expansion-panel>
          <v-expansion-panel
            value="uses"
            :title="
              uses.data.value
                ? t('uses.titleCount', { count: uses.data.value.length })
                : t('uses.title')
            "
          >
            <v-expansion-panel-text><UsedIn :asset-id="one.id" /></v-expansion-panel-text>
          </v-expansion-panel>
        </v-expansion-panels>
      </div>

      <v-divider />
      <div class="foot">
        <v-btn
          class="text-none"
          variant="tonal"
          :disabled="!exportable"
          :title="exportable ? undefined : t('assets.missing')"
          @click="exportAssets(assets)"
        >
          {{ t('assets.export') }}
        </v-btn>
        <v-spacer />
        <v-btn class="text-none" variant="tonal" @click="remove(assets)">
          {{ t('common.remove') }}
        </v-btn>
      </div>
    </template>
  </div>
</template>

<style scoped>
.detail {
  flex: 1 1 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.fields {
  flex: 1 1 0;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 12px;
}
.fields > * {
  flex: none;
}
.heading {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.foot {
  display: flex;
  padding: 8px 12px;
}
</style>
