import { useI18n } from 'vue-i18n'

import {
  deleteAsset,
  deleteAssets,
  getAsset,
  restoreAsset,
  updateAsset,
  updateAssets,
  type Asset,
} from '@/api'
import { useRefresh } from '@/data/refresh'
import { useRemovalMessage } from '@/data/removal'
import { useHighlightStore } from '@/stores/highlight'
import { useMessages } from '@/stores/messages'

import { changeForOne, type Change } from './shared'

/** Saves the files of assets through the browser, each under its asset's name. */
export function exportAssets(assets: readonly Pick<Asset, 'id'>[]) {
  for (const { id } of assets) {
    const link = document.createElement('a')
    link.href = `/api/assets/${encodeURIComponent(id)}/content?download=true`
    link.download = ''
    document.body.append(link)
    link.click()
    link.remove()
  }
}

/** Applies one change to one asset or to several; several are one step of undo. */
export function useAssetChange() {
  const refresh = useRefresh()
  return async (assets: readonly Asset[], change: Change) => {
    const [only] = assets
    if (!only) return
    if (assets.length === 1) {
      await updateAsset({ path: { id: only.id }, body: changeForOne(only, change) })
    } else {
      await updateAssets({ body: { ids: assets.map((asset) => asset.id), ...change } })
    }
    refresh('assets', 'tags', 'groups', 'actions')
  }
}

/** Removes assets at once and reports it with the offer to take it back. */
export function useAssetRemoval() {
  const { t } = useI18n()
  const { fail } = useMessages()
  const refresh = useRefresh()
  const reportRemoval = useRemovalMessage()
  const highlight = useHighlightStore()

  return async (assets: readonly Pick<Asset, 'id' | 'name'>[]) => {
    const [first] = assets
    if (!first) return
    const ids = assets.map((asset) => asset.id)
    try {
      if (ids.length === 1) await deleteAsset({ path: { id: first.id } })
      else await deleteAssets({ body: { ids } })
      highlight.drop(ids)
      refresh('assets', 'removed-items', 'actions')
      const removed = (await getAsset({ path: { id: first.id } })).data
      const name =
        ids.length > 1 ? t('history.several', { name: first.name, count: ids.length }) : first.name
      reportRemoval(name, removed.deletes_at, async () => {
        try {
          await Promise.all(ids.map((id) => restoreAsset({ path: { id } })))
        } catch (failure) {
          fail(failure)
        }
        refresh('assets', 'removed-items', 'actions')
      })
    } catch (failure) {
      fail(failure)
    }
  }
}
