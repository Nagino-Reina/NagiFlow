<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'
import { mdiArrowLeft } from '@mdi/js'

import {
  getSettings,
  listRemovedItems,
  purgeRemovedItems,
  restoreAsset,
  restoreCharacter,
  restoreProject,
  type RemovedItem,
} from '@/api'
import { DATE } from '@/data/dates'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'
import { removedKey } from '@/data/removed'
import { fileSize } from '@/data/sizes'
import { lastWorkAddress } from '@/router'
import { useDialogsStore } from '@/stores/dialogs'
import { useMessages } from '@/stores/messages'

/** What was removed: when each item is deleted for good, bringing it back,
 * and deleting it ahead of its period to free space. */
const i18n = useI18n()
const { t, d, n } = i18n
const dialogs = useDialogsStore()
const { say, fail } = useMessages()
const refresh = useRefresh()

const CHANGED = ['removed-items', 'projects', 'characters', 'assets', 'actions']
const RESTORE = { projects: restoreProject, characters: restoreCharacter, assets: restoreAsset }

const removed = useQuery({
  key: ['removed-items'],
  query: async () => (await listRemovedItems()).data,
})
const settings = useQuery({ key: ['settings'], query: async () => (await getSettings()).data })

const rows = computed(() =>
  (removed.data.value?.items ?? []).map((item) => ({ ...item, key: removedKey(item) })),
)
const selectedKeys = ref<string[]>([])
watch(rows, (listed) => {
  const keys = new Set(listed.map((row) => row.key))
  selectedKeys.value = selectedKeys.value.filter((key) => keys.has(key))
})
const selected = computed(() => rows.value.filter((row) => selectedKeys.value.includes(row.key)))

const headers = computed(() => [
  { title: t('removed.name'), key: 'name' },
  { title: t('removed.what'), key: 'what', sortable: false },
  { title: t('removed.removedOn'), key: 'removed_at' },
  { title: t('removed.deletedOn'), key: 'deletes_at' },
  { title: t('removed.size'), key: 'size', align: 'end' as const },
  { title: '', key: 'restore', sortable: false, align: 'end' as const },
])

const period = computed(() => {
  if (!settings.data.value) return ''
  const days = settings.data.value.removal_period_days
  return days === null ? t('removed.keptUntilDeleted') : t('removed.period', { days })
})

function whatOf(item: RemovedItem): string {
  if (item.resource === 'projects') return t('removed.project')
  if (item.resource === 'characters') return t('removed.character')
  return t(`kinds.${item.kind ?? 'other'}`)
}

async function restore(items: readonly RemovedItem[]) {
  try {
    for (const item of items) await RESTORE[item.resource]({ path: { id: item.id } })
    const [first] = items
    if (first) {
      say(
        items.length === 1
          ? t('removed.restored', { name: first.name })
          : t('removed.restoredCount', { count: items.length }),
      )
    }
  } catch (failure) {
    fail(failure)
  }
  refresh(...CHANGED)
}

async function purge(items: readonly RemovedItem[], all: boolean) {
  if (items.length === 0) return
  const asking = items.filter((item) => item.asks)
  if (asking.length > 0) {
    const yes = await dialogs.confirm({
      title: t('removed.purgeTitle', { count: items.length }),
      body: t('removed.purgeBody'),
      items: asking.map((item) => t('removed.itemNamed', { what: whatOf(item), name: item.name })),
      action: t('removed.purge'),
    })
    if (!yes) return
  }
  try {
    const body = all
      ? { all: true }
      : { items: items.map(({ resource, id }) => ({ resource, id })) }
    const { kept_as_global: kept } = (await purgeRemovedItems({ body })).data
    say(
      kept.length > 0
        ? t('removed.purgedKept', { names: kept.map((asset) => asset.name).join('、') })
        : t('removed.purged', { count: items.length }),
    )
  } catch (failure) {
    fail(failure)
  }
  refresh(...CHANGED)
}
</script>

<template>
  <main class="pa-6 removed">
    <div class="d-flex align-center ga-2 mb-2">
      <v-btn class="text-none" variant="text" :prepend-icon="mdiArrowLeft" :to="lastWorkAddress">
        {{ t('settings.back') }}
      </v-btn>
      <h1 class="text-title-large">{{ t('removed.title') }}</h1>
    </div>

    <p v-if="period" class="mb-2">
      {{ period }}
      <router-link :to="{ name: 'settings', params: { section: 'tool' } }">
        {{ t('removed.change') }}
      </router-link>
    </p>

    <v-progress-linear v-if="removed.isLoading.value" indeterminate />
    <v-alert v-if="removed.error.value" type="error" variant="tonal" class="mb-4">
      {{ errorMessage(removed.error.value, i18n) }}
    </v-alert>

    <v-empty-state
      v-else-if="removed.data.value && rows.length === 0"
      :title="t('removed.none')"
      :text="t('removed.noneHint')"
    />

    <template v-else-if="removed.data.value">
      <div class="d-flex align-center flex-wrap ga-2 mb-2">
        <span>
          {{
            t('removed.summary', {
              count: rows.length,
              size: fileSize(removed.data.value.total_size, (value) => n(value)),
            })
          }}
        </span>
        <v-spacer />
        <v-btn class="text-none" variant="tonal" @click="restore(rows)">
          {{ t('removed.restoreAll') }}
        </v-btn>
        <v-btn class="text-none" variant="tonal" color="error" @click="purge(rows, true)">
          {{ t('removed.purgeAll') }}
        </v-btn>
      </div>

      <v-data-table
        v-model="selectedKeys"
        :headers="headers"
        :items="rows"
        item-value="key"
        :items-per-page="-1"
        show-select
        hide-default-footer
      >
        <template #[`item.what`]="{ item }">{{ whatOf(item) }}</template>
        <template #[`item.removed_at`]="{ item }">
          {{ d(new Date(item.removed_at), DATE) }}
        </template>
        <template #[`item.deletes_at`]="{ item }">
          {{ item.deletes_at ? d(new Date(item.deletes_at), DATE) : t('removed.noDate') }}
        </template>
        <template #[`item.size`]="{ item }">
          {{ fileSize(item.size, (value) => n(value)) }}
        </template>
        <template #[`item.restore`]="{ item }">
          <v-btn
            class="text-none"
            size="small"
            variant="text"
            :aria-label="t('removed.restoreNamed', { name: item.name })"
            @click="restore([item])"
          >
            {{ t('common.restore') }}
          </v-btn>
        </template>
      </v-data-table>

      <div v-if="selected.length > 0" class="d-flex align-center ga-2 mt-3">
        <span>{{ t('removed.selected', { count: selected.length }) }}</span>
        <v-spacer />
        <v-btn class="text-none" variant="tonal" @click="restore(selected)">
          {{ t('common.restore') }}
        </v-btn>
        <v-btn class="text-none" variant="tonal" color="error" @click="purge(selected, false)">
          {{ t('removed.purge') }}
        </v-btn>
      </div>
    </template>
  </main>
</template>

<style scoped>
.removed {
  flex: 1 1 0;
  min-height: 0;
  overflow-y: auto;
}
</style>
