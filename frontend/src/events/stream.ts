export type ConnectionState = 'connecting' | 'open' | 'lost'

export type StreamMessage =
  | { kind: 'state'; state: ConnectionState }
  | { kind: 'event'; name: string; id: string; data: unknown }

export const EVENT_NAMES = ['progress', 'changed'] as const
const RETRY_MS = 3000

/** Holds one connection to the event stream and opens it again when the
 * browser gives up, which it does after an answer that is not a stream. */
export function openStream(onMessage: (message: StreamMessage) => void): () => ConnectionState {
  let state: ConnectionState = 'connecting'

  const setState = (next: ConnectionState) => {
    if (next === state) return
    state = next
    onMessage({ kind: 'state', state })
  }

  const connect = () => {
    const source = new EventSource('/api/events')
    source.onopen = () => setState('open')
    source.onerror = () => {
      setState('lost')
      if (source.readyState === EventSource.CLOSED) {
        source.close()
        setTimeout(connect, RETRY_MS)
      }
    }
    for (const name of EVENT_NAMES) {
      source.addEventListener(name, (event) => {
        const message = event as MessageEvent<string>
        onMessage({
          kind: 'event',
          name,
          id: message.lastEventId,
          data: JSON.parse(message.data),
        })
      })
    }
  }

  connect()
  return () => state
}
