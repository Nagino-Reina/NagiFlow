import { openStream, type StreamMessage } from './stream'

export interface StreamHandlers {
  onMessage(message: StreamMessage): void
  /** The tab was suspended and may have missed events. */
  onResume(): void
}

type WorkerMessage = StreamMessage | { kind: 'ask' } | { kind: 'dropped' }

/** Receives the event stream through the worker all tabs share, or through a
 * connection of this tab where the browser has no shared worker. */
export function followStream(handlers: StreamHandlers): void {
  if (typeof SharedWorker === 'undefined') {
    openStream(handlers.onMessage)
    return
  }

  const worker = new SharedWorker(new URL('./worker.ts', import.meta.url), {
    type: 'module',
    name: 'nagiflow-events',
  })
  const port = worker.port
  port.onmessage = ({ data }: MessageEvent<WorkerMessage>) => {
    if (data.kind === 'ask') port.postMessage('here')
    else if (data.kind === 'dropped') handlers.onResume()
    else handlers.onMessage(data)
  }
  port.start()

  window.addEventListener('pagehide', (event) => {
    if (!event.persisted) port.postMessage('leave')
  })
  const rejoin = () => {
    port.postMessage('join')
    handlers.onResume()
  }
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) rejoin()
  })
  document.addEventListener('resume', rejoin)
}
