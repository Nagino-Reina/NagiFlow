import { ref } from 'vue'
import { defineStore } from 'pinia'

import { afterClick, type ClickKeys } from '@/library/selection'

/** The assets that are highlighted, which the asset panel sets and the detail
 * panel shows. */
export const useHighlightStore = defineStore('highlight', () => {
  const ids = ref<string[]>([])
  const anchor = ref<string | null>(null)
  /** Counts the times the caret was asked into the Source field. */
  const sourceAsked = ref(0)
  /** The highlighted assets were imported just now. */
  const imported = ref(false)

  function set(next: string[]) {
    ids.value = next
    anchor.value = next.at(-1) ?? null
    imported.value = false
  }

  function click(order: readonly string[], id: string, keys: ClickKeys) {
    const next = afterClick(order, { ids: ids.value, anchor: anchor.value }, id, keys)
    ids.value = next.ids
    anchor.value = next.anchor
    imported.value = false
  }

  function showImported(next: string[]) {
    set(next)
    imported.value = true
    sourceAsked.value += 1
  }

  function drop(gone: readonly string[]) {
    if (!ids.value.some((id) => gone.includes(id))) return
    ids.value = ids.value.filter((id) => !gone.includes(id))
    if (anchor.value !== null && gone.includes(anchor.value)) anchor.value = ids.value.at(-1) ?? null
  }

  return { ids, anchor, sourceAsked, imported, set, click, showImported, drop }
})
