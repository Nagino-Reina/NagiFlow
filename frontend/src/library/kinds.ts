import {
  mdiCubeOutline,
  mdiFileOutline,
  mdiImageOutline,
  mdiMusicNote,
  mdiTextBoxOutline,
  mdiVideoOutline,
} from '@mdi/js'

import type { Asset } from '@/api'

export type AssetKind = Asset['kind']

export const KIND_ICONS: Record<AssetKind, string> = {
  text: mdiTextBoxOutline,
  audio: mdiMusicNote,
  model: mdiCubeOutline,
  image: mdiImageOutline,
  video: mdiVideoOutline,
  other: mdiFileOutline,
}

/** The kinds the filter and the import offer. */
export const OFFERED_KINDS: AssetKind[] = ['text', 'audio', 'model']
