import { ref } from 'vue'
import { defineStore } from 'pinia'

import type { ConnectionState } from '@/events/stream'

export const useConnectionStore = defineStore('connection', () => {
  const state = ref<ConnectionState>('connecting')
  return { state }
})
