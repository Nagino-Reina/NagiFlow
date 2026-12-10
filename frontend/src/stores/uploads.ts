import { ref } from 'vue'
import { defineStore } from 'pinia'
import { useQueryCache } from '@pinia/colada'

import { createAsset, deleteUpload, type Problem } from '@/api'
import { isProblem } from '@/data/errors'
import type { Place } from '@/library/scope'
import { sendFile, type Sending } from '@/library/send'
import { importedIds, isSettled, newRow, nextToSend, type UploadRow } from '@/library/uploads'

import { useHighlightStore } from './highlight'

/** The files on their way in. A row stays until its import has ended; a row
 * that failed stays until it is sent again or dismissed. */
export const useUploadsStore = defineStore('uploads', () => {
  const rows = ref<UploadRow[]>([])
  const cache = useQueryCache()
  const highlight = useHighlightStore()

  const sendings = new Map<number, Sending>()
  const givenUp = new Set<number>()
  let lastKey = 0

  function row(key: number) {
    return rows.value.find((candidate) => candidate.key === key)
  }

  function add(files: readonly File[], place: Place) {
    // Newest first, as the list of assets is.
    rows.value = [...files.map((file) => newRow((lastKey += 1), file, place)), ...rows.value]
    advance()
  }

  function advance() {
    for (const next of nextToSend(rows.value)) void send(next.key)
    if (rows.value.length === 0 || !isSettled(rows.value)) return

    const imported = importedIds(rows.value)
    rows.value = rows.value.filter((candidate) => candidate.state === 'failed')
    if (imported.length > 0) {
      void cache.invalidateQueries({ key: ['assets'] })
      highlight.showImported(imported)
    }
  }

  async function send(key: number) {
    const sent = row(key)
    if (!sent) return
    sent.state = 'sending'
    sent.sent = 0
    sent.problem = null

    let uploadId: string | null = null
    try {
      const sending = sendFile(sent.file, (bytes) => (sent.sent = bytes))
      sendings.set(key, sending)
      const upload = await sending.done
      uploadId = upload.id
      if (givenUp.has(key)) throw null
      const asset = (
        await createAsset({
          body: {
            name: sent.name,
            kind: sent.kind,
            ...sent.place,
            upload: { id: upload.id, file_name: sent.file.name },
          },
        })
      ).data
      sent.assetId = asset.id
      sent.state = 'done'
    } catch (failure) {
      if (uploadId !== null && sent.assetId === null) {
        void deleteUpload({ path: { id: uploadId } }).catch(() => {})
      }
      sent.problem = isProblem(failure) ? (failure as Problem) : null
      sent.state = 'failed'
    }
    sendings.delete(key)
    // A file given up too late, after it became an asset, is kept as that asset.
    if (givenUp.delete(key) && sent.state !== 'done') {
      rows.value = rows.value.filter((candidate) => candidate.key !== key)
    }
    advance()
  }

  /** Gives a file up while it is sent, or dismisses a row that failed. */
  function giveUp(key: number) {
    const sending = sendings.get(key)
    if (sending) {
      givenUp.add(key)
      sending.giveUp()
    } else {
      rows.value = rows.value.filter((candidate) => candidate.key !== key)
      advance()
    }
  }

  function sendAgain(key: number) {
    const failed = row(key)
    if (failed?.state !== 'failed') return
    failed.state = 'waiting'
    advance()
  }

  return { rows, add, giveUp, sendAgain }
})
