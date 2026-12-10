<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import type { ComponentPublicInstance } from 'vue'
import { useI18n } from 'vue-i18n'
import { useInfiniteQuery } from '@pinia/colada'

import { listAssets, type Asset } from '@/api'
import { errorMessage } from '@/data/errors'
import { useProjectId } from '@/projects/current'
import { useHighlightStore } from '@/stores/highlight'
import { useLibraryStore } from '@/stores/library'

import AssetMenu from './AssetMenu.vue'
import AssetRow from './AssetRow.vue'
import { placeOf } from './scope'
import { menuTargets } from './selection'

/** The assets of the chosen scope that pass the search and the filters. */
const PAGE_SIZE = 100
/** How close to the end of the list, in pixels, the next page is read. */
const READ_AHEAD = 320
const SEARCH_DELAY = 250

const i18n = useI18n()
const { t } = i18n
const library = useLibraryStore()
const highlight = useHighlightStore()
const projectId = useProjectId()

const search = ref(library.search.trim())
let waiting: ReturnType<typeof setTimeout> | undefined
watch(
  () => library.search,
  (typed) => {
    clearTimeout(waiting)
    waiting = setTimeout(() => (search.value = (typed ?? '').trim()), SEARCH_DELAY)
  },
)
onBeforeUnmount(() => clearTimeout(waiting))

const filters = computed(() => ({
  ...placeOf(library.choice, projectId.value),
  ...(library.kind ? { kind: library.kind } : {}),
  ...(library.tags.length > 0 ? { tag: library.tags } : {}),
  ...(library.groupId ? { group_id: library.groupId } : {}),
  ...(search.value ? { q: search.value } : {}),
}))

const list = useInfiniteQuery({
  key: () => ['assets', 'list', filters.value],
  query: async ({ pageParam }) =>
    (
      await listAssets({
        query: { ...filters.value, page_size: PAGE_SIZE, page_token: pageParam ?? undefined },
      })
    ).data,
  initialPageParam: null as string | null,
  getNextPageParam: (last) => last.next_page_token,
})

const assets = computed(() => (list.data.value?.pages ?? []).flatMap((page) => page.items))
const order = computed(() => assets.value.map((asset) => asset.id))
const narrowed = computed(() => library.filtered || search.value !== '')

const scroller = ref<ComponentPublicInstance | null>(null)
function readOn() {
  const element = scroller.value?.$el as HTMLElement | undefined
  if (!element || !list.hasNextPage.value || list.isLoading.value) return
  if (element.scrollTop + element.clientHeight >= element.scrollHeight - READ_AHEAD) {
    void list.loadNextPage()
  }
}
// A page that does not fill the panel leaves nothing to scroll, so the end of
// the list is looked at again after every page.
watch(assets, () => nextTick(readOn))

const menuOpen = ref(false)
const menuAt = shallowRef<HTMLElement | [number, number] | null>(null)
const menuAssets = shallowRef<Asset[]>([])

function openMenu(asset: Asset, at: HTMLElement | [number, number]) {
  const ids = menuTargets(highlight.ids, asset.id)
  if (!highlight.ids.includes(asset.id)) highlight.set([asset.id])
  menuAssets.value = assets.value.filter((listed) => ids.includes(listed.id))
  menuAt.value = at
  menuOpen.value = true
}
</script>

<template>
  <div class="list">
    <v-progress-linear v-if="list.isLoading.value" indeterminate />
    <v-alert v-if="list.error.value" type="error" variant="tonal" class="ma-2">
      {{ errorMessage(list.error.value, i18n) }}
    </v-alert>
    <v-virtual-scroll
      v-if="assets.length > 0"
      ref="scroller"
      class="rows"
      role="listbox"
      aria-multiselectable="true"
      :aria-label="t('assets.title')"
      :items="assets"
      :item-height="32"
      item-key="id"
      @scroll.passive="readOn"
    >
      <template #default="{ item }">
        <AssetRow
          :asset="item"
          :highlighted="highlight.ids.includes(item.id)"
          @pick="highlight.click(order, item.id, $event)"
          @menu="openMenu(item, $event)"
        />
      </template>
    </v-virtual-scroll>
    <v-empty-state
      v-else-if="list.data.value && narrowed"
      :title="t('assets.noMatch')"
      size="0"
    />
    <v-empty-state
      v-else-if="list.data.value"
      :title="t('assets.none')"
      :text="t('assets.noneHint')"
      size="0"
    />
    <AssetMenu v-model="menuOpen" :assets="menuAssets" :at="menuAt" />
  </div>
</template>

<style scoped>
.list {
  flex: 1 1 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.rows {
  flex: 1 1 0;
  min-height: 0;
}
</style>
