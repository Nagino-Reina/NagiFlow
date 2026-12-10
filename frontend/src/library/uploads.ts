import type { Asset, Problem } from '@/api'

import type { Place } from './scope'

export type UploadState = 'waiting' | 'sending' | 'done' | 'failed'

export interface UploadRow {
  key: number
  file: File
  name: string
  kind: Asset['kind']
  place: Place
  state: UploadState
  /** Bytes sent, out of the size of the file. */
  sent: number
  /** Why it failed: the answer of the backend, or null when it gave none. */
  problem: Problem | null
  /** The asset the file became. */
  assetId: string | null
}

/** How many files are sent at the same time. */
export const SENT_TOGETHER = 3

const KINDS: Record<string, Asset['kind']> = {
  txt: 'text',
  md: 'text',
  srt: 'text',
  vtt: 'text',
  lab: 'text',
  csv: 'text',
  json: 'text',
  docx: 'text',
  epub: 'text',
  wav: 'audio',
  flac: 'audio',
  mp3: 'audio',
  m4a: 'audio',
  aac: 'audio',
  ogg: 'audio',
  opus: 'audio',
  pth: 'model',
  ckpt: 'model',
  safetensors: 'model',
  onnx: 'model',
  gguf: 'model',
}

/** Text that the work area can show as it is. */
export const PLAIN_TEXT = ['txt', 'md', 'srt', 'vtt', 'lab', 'csv', 'json']

export function extensionOf(fileName: string): string {
  const dot = fileName.lastIndexOf('.')
  return dot > 0 ? fileName.slice(dot + 1).toLowerCase() : ''
}

export function kindOf(fileName: string): Asset['kind'] {
  return KINDS[extensionOf(fileName)] ?? 'other'
}

export function nameOf(fileName: string): string {
  const dot = fileName.lastIndexOf('.')
  return dot > 0 ? fileName.slice(0, dot) : fileName
}

export function newRow(key: number, file: File, place: Place): UploadRow {
  return {
    key,
    file,
    name: nameOf(file.name),
    kind: kindOf(file.name),
    place,
    state: 'waiting',
    sent: 0,
    problem: null,
    assetId: null,
  }
}

/** The rows to start sending now, oldest first. */
export function nextToSend(rows: readonly UploadRow[], together = SENT_TOGETHER): UploadRow[] {
  const sending = rows.filter((row) => row.state === 'sending').length
  return rows.filter((row) => row.state === 'waiting').slice(0, Math.max(0, together - sending))
}

export function isSettled(rows: readonly UploadRow[]): boolean {
  return rows.every((row) => row.state === 'done' || row.state === 'failed')
}

/** The assets of an import that has ended, in the order of their files. */
export function importedIds(rows: readonly UploadRow[]): string[] {
  return rows.flatMap((row) => (row.state === 'done' && row.assetId ? [row.assetId] : []))
}

export function percentSent(row: UploadRow): number {
  if (row.state === 'done') return 100
  return row.file.size > 0 ? Math.min(100, Math.floor((row.sent / row.file.size) * 100)) : 0
}
