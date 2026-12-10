<script setup lang="ts">
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useQuery } from '@pinia/colada'

import { getAsset, getAssetContent, listModelFormats } from '@/api'
import { errorMessage } from '@/data/errors'
import { useHighlightStore } from '@/stores/highlight'

import FileFacts from './FileFacts.vue'
import { KIND_ICONS } from './kinds'
import MadeFrom from './MadeFrom.vue'
import { PLAIN_TEXT } from './uploads'
import UsedIn from './UsedIn.vue'

/** Shows what the chosen asset is, on the screen of assets without a project.
 * The address names the asset, so that a reload returns to it. */
/** The largest text, in bytes, that is shown whole. */
const TEXT_SHOWN_UP_TO = 2 * 1024 * 1024

const i18n = useI18n()
const { t } = i18n
const route = useRoute()
const router = useRouter()
const highlight = useHighlightStore()

const id = computed(() => (typeof route.params.id === 'string' ? route.params.id : ''))

watch(
  id,
  (named) => {
    if (named && !highlight.ids.includes(named)) highlight.set([named])
  },
  { immediate: true },
)
watch(
  () => highlight.ids,
  (ids) => {
    if (route.name !== 'assets') return
    const shown = ids.includes(id.value) ? id.value : (ids[0] ?? '')
    if (shown !== id.value) void router.replace({ name: 'assets', params: { id: shown } })
  },
  { immediate: true },
)

const asset = useQuery({
  key: () => ['assets', id.value],
  query: async () => (await getAsset({ path: { id: id.value } })).data,
  enabled: () => id.value !== '',
})
const shown = computed(() => (id.value && asset.data.value?.id === id.value ? asset.data.value : null))

const showsText = computed(
  () =>
    shown.value !== null &&
    shown.value.kind === 'text' &&
    !shown.value.missing &&
    PLAIN_TEXT.includes(shown.value.extension ?? ''),
)
const textTooLong = computed(() => (shown.value?.size ?? 0) > TEXT_SHOWN_UP_TO)
const text = useQuery({
  key: () => ['assets', id.value, 'content'],
  query: async () =>
    (await getAssetContent({ path: { id: id.value }, parseAs: 'text' })).data as unknown as string,
  enabled: () => showsText.value && !textTooLong.value,
})

const formats = useQuery({
  key: ['model-formats'],
  query: async () => (await listModelFormats()).data.items,
  enabled: () => Boolean(shown.value?.format),
})
const format = computed(() =>
  (formats.data.value ?? []).find((candidate) => candidate.name === shown.value?.format),
)
</script>

<template>
  <div class="asset-work">
    <v-progress-linear v-if="asset.isLoading.value" indeterminate />
    <v-empty-state v-if="!id" :title="t('assetWork.choose')" :text="t('assetWork.chooseHint')" />
    <v-empty-state v-else-if="asset.error.value" :title="errorMessage(asset.error.value, i18n)" />
    <v-empty-state
      v-else-if="shown?.removed_at"
      :title="t('assetWork.removed', { name: shown.name })"
    >
      <template #actions>
        <v-btn class="text-none" variant="tonal" :to="{ name: 'removed' }">
          {{ t('removed.title') }}
        </v-btn>
      </template>
    </v-empty-state>

    <article v-else-if="shown" class="content">
      <h1 class="heading text-title-large">
        <v-icon :icon="KIND_ICONS[shown.kind]" />
        <span class="text-truncate">{{ shown.name }}</span>
      </h1>
      <p v-if="shown.description" class="description">{{ shown.description }}</p>

      <section v-if="showsText">
        <h2 class="text-title-small mb-2">{{ t('assetWork.text') }}</h2>
        <p v-if="textTooLong" class="text-medium-emphasis">{{ t('assetWork.textTooLong') }}</p>
        <v-progress-linear v-else-if="text.isLoading.value" indeterminate />
        <v-alert v-else-if="text.error.value" type="error" variant="tonal">
          {{ errorMessage(text.error.value, i18n) }}
        </v-alert>
        <pre v-else class="text">{{ text.data.value }}</pre>
      </section>

      <section v-if="shown.format">
        <h2 class="text-title-small mb-2">{{ t('assetWork.model') }}</h2>
        <p>{{ t('models.formatIs', { format: shown.format }) }}</p>
        <v-table v-if="format" class="mt-2">
          <thead>
            <tr>
              <th scope="col">{{ t('assetWork.file') }}</th>
              <th scope="col">{{ t('assetWork.fileUse') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="file in format.files" :key="file.name">
              <td>{{ file.name }}</td>
              <td>{{ file.description }}</td>
            </tr>
          </tbody>
        </v-table>
      </section>

      <section>
        <h2 class="text-title-small mb-2">{{ t('file.title') }}</h2>
        <FileFacts :asset="shown" />
      </section>
      <section>
        <h2 class="text-title-small mb-2">{{ t('sources.title') }}</h2>
        <MadeFrom :asset-id="shown.id" />
      </section>
      <section>
        <h2 class="text-title-small mb-2">{{ t('uses.title') }}</h2>
        <UsedIn :asset-id="shown.id" />
      </section>
    </article>
  </div>
</template>

<style scoped>
.asset-work {
  flex: 1 1 0;
  min-height: 0;
  overflow-y: auto;
}
.content {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding: 16px 24px 32px;
}
.heading {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.description {
  white-space: pre-wrap;
}
.text {
  margin: 0;
  padding: 12px;
  max-height: 60vh;
  overflow: auto;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-family: inherit;
  line-height: 1.7;
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-radius: 4px;
}
</style>
