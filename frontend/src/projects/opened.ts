/** How many projects the order of opening remembers. */
export const OPENED_KEPT = 100

/** The order of opening, most recent first, after one more project was opened. */
export function afterOpening(order: readonly string[], id: string): string[] {
  return [id, ...order.filter((other) => other !== id)].slice(0, OPENED_KEPT)
}

/** Projects by when each was last opened, most recent first; those never
 * opened follow in the order they were given. */
export function byLastOpened<T extends { id: string }>(
  projects: readonly T[],
  order: readonly string[],
): T[] {
  const place = new Map(order.map((id, index) => [id, index]))
  return [...projects].sort(
    (a, b) => (place.get(a.id) ?? order.length) - (place.get(b.id) ?? order.length),
  )
}

/** The project opened most recently among those that still exist. */
export function lastOpened(order: readonly string[], existing: Iterable<string>): string | null {
  const ids = new Set(existing)
  return order.find((id) => ids.has(id)) ?? null
}
