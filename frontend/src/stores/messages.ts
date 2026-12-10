import { ref } from 'vue'
import { defineStore } from 'pinia'
import { useI18n } from 'vue-i18n'

import { errorMessage } from '@/data/errors'

export interface Message {
  text: string
  /** Takes back what the message reports. */
  undo?: () => unknown
  color?: string
  timeout?: number
}

/** How long a message that offers to take something back stays. */
export const UNDO_OFFERED_FOR = 10000

export const useMessagesStore = defineStore('messages', () => {
  const queue = ref<Message[]>([])

  function say(text: string, undo?: () => unknown) {
    queue.value.push(undo ? { text, undo, timeout: UNDO_OFFERED_FOR } : { text })
  }

  /** A failure stays until it is closed. */
  function fail(text: string) {
    queue.value.push({ text, color: 'error', timeout: -1 })
  }

  return { queue, say, fail }
})

/** For a component: reports a result, or a failed request by its code. */
export function useMessages() {
  const store = useMessagesStore()
  const i18n = useI18n()
  return {
    say: store.say,
    fail: (error: unknown) => store.fail(errorMessage(error, i18n)),
  }
}
