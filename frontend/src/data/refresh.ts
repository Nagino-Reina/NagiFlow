import { useQueryCache } from '@pinia/colada'

/** Reads the named resources again after the screen's own change, without
 * waiting for the notice of it. */
export function useRefresh() {
  const cache = useQueryCache()
  return (...resources: string[]) => {
    for (const resource of resources) void cache.invalidateQueries({ key: [resource] })
  }
}
