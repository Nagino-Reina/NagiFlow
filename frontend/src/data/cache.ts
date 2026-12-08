import type { Pinia } from 'pinia'
import { useQueryCache } from '@pinia/colada'

import { followStream } from '@/events/connection'
import type { StreamMessage } from '@/events/stream'
import { useConnectionStore } from '@/stores/connection'

interface Changed {
  operation: string
  resource: string
  id: string | null
}

/** Keeps what the screens show in step with the backend: a notice of a change
 * marks the queries of its resource as out of date, and a connection that
 * returns marks all of them, because notices sent meanwhile are not repeated. */
export function applyStreamMessage(pinia: Pinia, message: StreamMessage): void {
  const cache = useQueryCache(pinia)
  const connection = useConnectionStore(pinia)

  if (message.kind === 'state') {
    const returned = connection.state === 'lost' && message.state === 'open'
    connection.state = message.state
    if (returned) void cache.invalidateQueries()
  } else if (message.name === 'changed') {
    void cache.invalidateQueries({ key: [(message.data as Changed).resource] })
  }
}

export function refreshEverything(pinia: Pinia): void {
  void useQueryCache(pinia).invalidateQueries()
}

export function followEvents(pinia: Pinia): void {
  followStream({
    onMessage: (message) => applyStreamMessage(pinia, message),
    onResume: () => refreshEverything(pinia),
  })
}
