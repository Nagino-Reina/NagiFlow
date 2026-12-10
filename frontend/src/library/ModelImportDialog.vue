<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { createAsset, deleteUpload, listModelFormats, type ModelFile } from '@/api'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'
import { useHighlightStore } from '@/stores/highlight'

import type { Place } from './scope'
import { sendFile } from './send'
import { nameOf } from './uploads'

/** Imports a model made of several files: the format, then one file for each
 * place the format lists. */
const props = defineProps<{ place: Place }>()
const open = defineModel<boolean>({ required: true })

const i18n = useI18n()
const { t } = i18n
const refresh = useRefresh()
const highlight = useHighlightStore()

const formats = useQuery({
  key: ['model-formats'],
  query: async () => (await listModelFormats()).data.items,
})

const formatName = ref<string | null>(null)
const chosen = ref<Record<string, File>>({})
const busy = ref(false)
const sentBytes = ref(0)
const error = ref('')

const format = computed(
  () => (formats.data.value ?? []).find((candidate) => candidate.name === formatName.value) ?? null,
)
const files = computed(() =>
  (format.value?.files ?? []).flatMap((place) => {
    const file = chosen.value[place.name]
    return file ? [{ name: place.name, file }] : []
  }),
)
const complete = computed(
  () => format.value !== null && files.value.length === format.value.files.length,
)
const totalBytes = computed(() => files.value.reduce((sum, { file }) => sum + file.size, 0))

watch([open, () => formats.data.value], () => {
  const [only, ...others] = formats.data.value ?? []
  if (open.value && formatName.value === null && only && others.length === 0) {
    formatName.value = only.name
  }
})
watch(open, (isOpen) => {
  if (isOpen) return
  chosen.value = {}
  error.value = ''
})
watch(formatName, () => (chosen.value = {}))

function choose(place: string, given: File | File[] | null | undefined) {
  const file = Array.isArray(given) ? given[0] : given
  const next = { ...chosen.value }
  if (file) next[place] = file
  else delete next[place]
  chosen.value = next
  error.value = ''
}

async function importModel() {
  const [first] = files.value
  if (!format.value || !complete.value || !first) return
  busy.value = true
  error.value = ''
  sentBytes.value = 0
  const taken: ModelFile[] = []
  try {
    let before = 0
    for (const { name, file } of files.value) {
      const start = before
      const upload = await sendFile(file, (sent) => (sentBytes.value = start + sent)).done
      taken.push({ name, upload_id: upload.id })
      before += file.size
    }
    const asset = (
      await createAsset({
        body: {
          name: nameOf(first.file.name),
          kind: 'model',
          ...props.place,
          format: format.value.name,
          files: taken,
        },
      })
    ).data
    refresh('assets', 'actions')
    highlight.showImported([asset.id])
    open.value = false
  } catch (failure) {
    for (const { upload_id: id } of taken) void deleteUpload({ path: { id } }).catch(() => {})
    error.value = errorMessage(failure, i18n)
  }
  busy.value = false
}
</script>

<template>
  <v-dialog v-model="open" max-width="560" :persistent="busy">
    <v-card :title="t('models.import')">
      <v-form @submit.prevent="importModel">
        <v-card-text class="d-flex flex-column ga-3">
          <v-progress-linear v-if="formats.isLoading.value" indeterminate />
          <v-alert v-if="formats.error.value" type="error" variant="tonal">
            {{ errorMessage(formats.error.value, i18n) }}
          </v-alert>
          <v-alert v-else-if="formats.data.value?.length === 0" type="info" variant="tonal">
            {{ t('models.noFormats') }}
          </v-alert>
          <v-select
            v-if="(formats.data.value?.length ?? 0) > 1"
            v-model="formatName"
            :items="formats.data.value"
            item-title="name"
            item-value="name"
            :label="t('models.format')"
            :disabled="busy"
            hide-details
            autofocus
          />
          <p v-else-if="format">{{ t('models.formatIs', { format: format.name }) }}</p>
          <v-file-input
            v-for="place in format?.files ?? []"
            :key="`${format?.name}/${place.name}`"
            :model-value="chosen[place.name] ?? null"
            :label="place.name"
            :hint="place.description"
            :disabled="busy"
            persistent-hint
            prepend-icon=""
            @update:model-value="choose(place.name, $event)"
          />
          <v-progress-linear
            v-if="busy"
            :model-value="totalBytes > 0 ? (sentBytes / totalBytes) * 100 : 0"
            :aria-label="t('models.sending')"
          />
          <v-alert v-if="error" type="error" variant="tonal">{{ error }}</v-alert>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn class="text-none" :disabled="busy" @click="open = false">
            {{ t('common.cancel') }}
          </v-btn>
          <v-btn
            class="text-none"
            color="primary"
            variant="flat"
            type="submit"
            :disabled="!complete || busy"
            :loading="busy"
          >
            {{ t('assets.import') }}
          </v-btn>
        </v-card-actions>
      </v-form>
    </v-card>
  </v-dialog>
</template>
