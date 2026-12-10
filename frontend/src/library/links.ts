import { useQuery } from '@pinia/colada'

import { getAsset, listAssetSources, listAssetUses, type Asset } from '@/api'
import { isProblem } from '@/data/errors'

/** What an asset was made from. */
export function useSources(id: () => string) {
  return useQuery({
    key: () => ['assets', id(), 'sources'],
    query: async () => (await listAssetSources({ path: { id: id() } })).data.items,
    enabled: () => id() !== '',
  })
}

/** Where an asset is used. */
export function useUses(id: () => string) {
  return useQuery({
    key: () => ['assets', id(), 'uses'],
    query: async () => (await listAssetUses({ path: { id: id() } })).data.items,
    enabled: () => id() !== '',
  })
}

/** How many assets are read at the same time. */
const READ_TOGETHER = 8

/** Reads assets by identifier, in the order given. One that no longer exists
 * or was removed is left out. */
export async function readAssets(ids: readonly string[]): Promise<Asset[]> {
  const found: (Asset | null)[] = []
  for (let start = 0; start < ids.length; start += READ_TOGETHER) {
    const part = ids.slice(start, start + READ_TOGETHER).map(async (id) => {
      try {
        const asset = (await getAsset({ path: { id } })).data
        return asset.removed_at === null ? asset : null
      } catch (failure) {
        if (isProblem(failure) && failure.status === 404) return null
        throw failure
      }
    })
    found.push(...(await Promise.all(part)))
  }
  return found.filter((asset) => asset !== null)
}
