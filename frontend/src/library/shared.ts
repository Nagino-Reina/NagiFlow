import type { Asset, AssetsUpdate, AssetUpdate } from '@/api'

export interface Shared<T> {
  /** The value every asset has; meaningless when they differ. */
  value: T | null
  /** The assets do not all have the same value. */
  several: boolean
}

export function sharedValue<T>(values: readonly (T | null)[]): Shared<T> {
  const first = values[0] ?? null
  const several = values.some((value) => (value ?? null) !== first)
  return { value: several ? null : first, several }
}

export interface SharedSet {
  /** What every asset has. */
  all: string[]
  /** What only some of them have. */
  some: string[]
}

export function sharedSet(sets: readonly (readonly string[])[]): SharedSet {
  const counts = new Map<string, number>()
  for (const set of sets) for (const member of new Set(set)) counts.set(member, (counts.get(member) ?? 0) + 1)
  const all: string[] = []
  const some: string[] = []
  for (const [member, count] of counts) (count === sets.length ? all : some).push(member)
  return { all, some }
}

/** What to add and what to take away so that every asset has exactly `wanted`
 * of the members shown, leaving alone those only some have and that stay. */
export function setChange(
  shown: SharedSet,
  wanted: readonly string[],
): { add: string[]; remove: string[] } {
  const before = new Set([...shown.all, ...shown.some])
  const after = new Set(wanted)
  return {
    add: wanted.filter((member) => !before.has(member)),
    remove: [...before].filter((member) => !after.has(member)),
  }
}

/** A change to assets. The name and the description are of one asset only. */
export type Change = Omit<AssetsUpdate, 'ids'> & Pick<AssetUpdate, 'name' | 'description'>

function without(members: readonly string[], taken: readonly string[] = []): string[] {
  return members.filter((member) => !taken.includes(member))
}

/** The same change for one asset, whose sets are sent whole. */
export function changeForOne(asset: Asset, change: Change): AssetUpdate {
  const {
    add_tags: addTags,
    remove_tags: removeTags,
    add_group_ids: addGroups,
    remove_group_ids: removeGroups,
    ...values
  } = change
  const body: AssetUpdate = { ...values }
  if (addTags || removeTags) {
    body.tags = [...new Set([...without(asset.tags, removeTags), ...(addTags ?? [])])]
  }
  if (addGroups || removeGroups) {
    body.group_ids = [...new Set([...without(asset.group_ids, removeGroups), ...(addGroups ?? [])])]
  }
  return body
}
