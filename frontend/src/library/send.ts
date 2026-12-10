import type { Upload } from '@/api'
import { isProblem } from '@/data/errors'

export interface Sending {
  /** Resolves with the upload; rejects with the backend's answer, or with
   * null when the connection failed or the sending was given up. */
  done: Promise<Upload>
  giveUp: () => void
}

/** Sends a file as the body of one request. `fetch` reports no progress of
 * what it sends, so this is the one request made without the generated client. */
export function sendFile(file: File, onProgress: (sent: number) => void): Sending {
  const request = new XMLHttpRequest()
  const done = new Promise<Upload>((resolve, reject) => {
    request.upload.addEventListener('progress', (event) => onProgress(event.loaded))
    request.addEventListener('load', () => {
      let answer: unknown = null
      try {
        answer = JSON.parse(request.responseText)
      } catch {
        // An answer that is not JSON is reported as an unreachable backend.
      }
      if (request.status === 201 && answer !== null) resolve(answer as Upload)
      else reject(isProblem(answer) ? answer : null)
    })
    request.addEventListener('error', () => reject(null))
    request.addEventListener('abort', () => reject(null))
  })
  request.open('POST', '/api/uploads')
  request.setRequestHeader('Content-Type', 'application/octet-stream')
  request.send(file)
  return { done, giveUp: () => request.abort() }
}
