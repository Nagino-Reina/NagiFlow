export interface Highlight {
  ids: string[]
  /** The row a range with Shift is measured from. */
  anchor: string | null
}

export interface ClickKeys {
  ctrl: boolean
  shift: boolean
}

/** The highlight after a click on a row: alone it highlights that row, Ctrl
 * adds or takes away the row, Shift takes every row from the anchor to it. */
export function afterClick(
  order: readonly string[],
  current: Highlight,
  id: string,
  keys: ClickKeys,
): Highlight {
  if (keys.shift) {
    const from = current.anchor === null ? -1 : order.indexOf(current.anchor)
    const to = order.indexOf(id)
    if (from === -1 || to === -1) return { ids: [id], anchor: id }
    const range = order.slice(Math.min(from, to), Math.max(from, to) + 1)
    const kept = keys.ctrl ? current.ids.filter((other) => !range.includes(other)) : []
    return { ids: [...kept, ...range], anchor: current.anchor }
  }
  if (keys.ctrl) {
    const ids = current.ids.includes(id)
      ? current.ids.filter((other) => other !== id)
      : [...current.ids, id]
    return { ids, anchor: id }
  }
  return { ids: [id], anchor: id }
}

/** What a menu opened on a row acts on: every highlighted row when the row is
 * one of them, otherwise that row alone. */
export function menuTargets(highlighted: readonly string[], id: string): string[] {
  return highlighted.includes(id) ? [...highlighted] : [id]
}
