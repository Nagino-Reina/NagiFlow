import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { Asset } from '@/api'
import type { ScopeChoice } from '@/library/scope'

/** What the asset panel lists: the scope, the search and the filters. */
export const useLibraryStore = defineStore('library', () => {
  const choice = ref<ScopeChoice>('here')
  const search = ref('')
  const kind = ref<Asset['kind'] | null>(null)
  const tags = ref<string[]>([])
  const groupId = ref<string | null>(null)

  const filtered = computed(
    () => kind.value !== null || tags.value.length > 0 || groupId.value !== null,
  )

  function toggleTag(tag: string) {
    tags.value = tags.value.includes(tag)
      ? tags.value.filter((other) => other !== tag)
      : [...tags.value, tag]
  }

  return { choice, search, kind, tags, groupId, filtered, toggleTag }
})
