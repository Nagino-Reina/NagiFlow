import type { RemovedItem } from '@/api'

const DAY = 24 * 60 * 60 * 1000

/** One string that names a removed item among those of every resource. */
export function removedKey(item: Pick<RemovedItem, 'resource' | 'id'>): string {
  return `${item.resource}/${item.id}`
}

/** How many removed items a period of `days` deletes at the next check:
 * those removed at least that long ago. */
export function dueWithin(items: readonly RemovedItem[], days: number, now: Date): number {
  const limit = now.getTime() - days * DAY
  return items.filter((item) => new Date(item.removed_at).getTime() <= limit).length
}
