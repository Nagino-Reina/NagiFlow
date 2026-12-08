import { openStream, type StreamMessage } from './stream'
import { TabList } from './tabs'

const ASK_EVERY_MS = 30_000

interface Port {
  postMessage(message: unknown): void
  start(): void
  onmessage: ((event: MessageEvent) => void) | null
}

const worker = self as unknown as { onconnect: ((event: { ports: Port[] }) => void) | null }
const tabs = new TabList<Port>()

const currentState = openStream((message: StreamMessage) => {
  for (const port of tabs.tabs) port.postMessage(message)
})

worker.onconnect = (event) => {
  const port = event.ports[0]!
  const join = () => {
    tabs.join(port)
    port.postMessage({ kind: 'state', state: currentState() })
  }
  port.onmessage = (message) => {
    if (message.data === 'leave') tabs.leave(port)
    else if (message.data === 'join') join()
    else if (message.data === 'here' && !tabs.answered(port)) {
      port.postMessage({ kind: 'dropped' })
    }
  }
  port.start()
  join()
}

setInterval(() => {
  for (const port of tabs.toAsk()) port.postMessage({ kind: 'ask' })
}, ASK_EVERY_MS)
