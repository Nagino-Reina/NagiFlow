import type { Asset } from '@/api'

/** A place assets belong to. */
export type Place =
  | { scope: 'global' }
  | { scope: 'project'; project_id: string }
  | { scope: 'character'; character_id: string }

/** What the menu of the scope holds: the open project, global, or a character's identifier. */
export type ScopeChoice = 'here' | 'global' | string

export function placeOf(choice: ScopeChoice, projectId: string | null): Place {
  if (choice === 'global') return { scope: 'global' }
  if (choice === 'here') {
    return projectId === null ? { scope: 'global' } : { scope: 'project', project_id: projectId }
  }
  return { scope: 'character', character_id: choice }
}

export function placeOfAsset(asset: Asset): Place {
  if (asset.scope === 'project' && asset.project_id) {
    return { scope: 'project', project_id: asset.project_id }
  }
  if (asset.scope === 'character' && asset.character_id) {
    return { scope: 'character', character_id: asset.character_id }
  }
  return { scope: 'global' }
}

/** One string for a place, as the value of a selection list. */
export function placeKey(place: Place): string {
  if (place.scope === 'project') return `project:${place.project_id}`
  if (place.scope === 'character') return `character:${place.character_id}`
  return 'global'
}

export function placeFromKey(key: string): Place {
  const [scope, id] = key.split(':')
  if (scope === 'project' && id) return { scope, project_id: id }
  if (scope === 'character' && id) return { scope, character_id: id }
  return { scope: 'global' }
}

/** The members a change of an asset's place sends: the identifier the new
 * scope does not use is cleared. */
export function placeChange(place: Place) {
  return {
    scope: place.scope,
    project_id: place.scope === 'project' ? place.project_id : null,
    character_id: place.scope === 'character' ? place.character_id : null,
  }
}
