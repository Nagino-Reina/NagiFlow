import { createApp, defineComponent, h } from 'vue'
import { createPinia, type Pinia } from 'pinia'
import { PiniaColada, useQuery } from '@pinia/colada'
import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'

import { useConnectionStore } from '@/stores/connection'

import { applyStreamMessage, refreshEverything } from '../cache'

const KEYS = [['projects'], ['projects', '7'], ['tasks']]

describe('queries after an event', () => {
  let pinia: Pinia
  let reads: Record<string, number>

  beforeEach(async () => {
    pinia = createPinia()
    reads = {}
    const Screen = defineComponent({
      setup() {
        for (const key of KEYS) {
          const name = key.join('/')
          reads[name] = 0
          useQuery({ key, query: async () => ++reads[name]! })
        }
        return () => h('div')
      },
    })
    createApp(Screen).use(pinia).use(PiniaColada).mount(document.createElement('div'))
    await flushPromises()
  })

  it('each query reads once when its screen opens', () => {
    expect(reads).toEqual({ projects: 1, 'projects/7': 1, tasks: 1 })
  })

  const changed = (resource: string) =>
    ({
      kind: 'event',
      name: 'changed',
      id: '',
      data: { operation: 'update_project', resource, id: '7' },
    }) as const

  it('a notice of a change reads the queries of its resource again and no others', async () => {
    applyStreamMessage(pinia, changed('projects'))
    await flushPromises()
    expect(reads).toEqual({ projects: 2, 'projects/7': 2, tasks: 1 })
  })

  it('a progress event reads nothing again', async () => {
    applyStreamMessage(pinia, { kind: 'event', name: 'progress', id: '4', data: {} })
    await flushPromises()
    expect(reads).toEqual({ projects: 1, 'projects/7': 1, tasks: 1 })
  })

  it('a connection that returns reads every query again', async () => {
    applyStreamMessage(pinia, { kind: 'state', state: 'open' })
    await flushPromises()
    expect(reads).toEqual({ projects: 1, 'projects/7': 1, tasks: 1 })

    applyStreamMessage(pinia, { kind: 'state', state: 'lost' })
    expect(useConnectionStore(pinia).state).toBe('lost')
    applyStreamMessage(pinia, { kind: 'state', state: 'open' })
    expect(useConnectionStore(pinia).state).toBe('open')
    await flushPromises()
    expect(reads).toEqual({ projects: 2, 'projects/7': 2, tasks: 2 })
  })

  it('a tab that was suspended reads every query again', async () => {
    refreshEverything(pinia)
    await flushPromises()
    expect(reads).toEqual({ projects: 2, 'projects/7': 2, tasks: 2 })
  })
})
