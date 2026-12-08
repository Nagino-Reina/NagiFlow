import { reactive, ref, watch } from 'vue'
import { defineStore } from 'pinia'

import { STARTING_SIZES, type PanelState } from '@/layout/sizes'

export type Appearance = 'system' | 'light' | 'dark'
export type PanelName = keyof typeof STARTING_SIZES

const STORAGE_KEY = 'nagiflow.preferences'
const APPEARANCES: Appearance[] = ['system', 'light', 'dark']

function readStored(): Record<string, unknown> {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')
    return typeof stored === 'object' && stored !== null ? (stored as Record<string, unknown>) : {}
  } catch {
    return {}
  }
}

function panelFrom(stored: unknown, startingSize: number): PanelState {
  const value = (typeof stored === 'object' && stored !== null ? stored : {}) as Partial<PanelState>
  return {
    size: typeof value.size === 'number' && Number.isFinite(value.size) ? value.size : startingSize,
    collapsed: value.collapsed === true,
  }
}

export const usePreferencesStore = defineStore('preferences', () => {
  const stored = readStored()
  const storedPanels = (stored.panels ?? {}) as Record<string, unknown>

  const appearance = ref<Appearance>(
    APPEARANCES.includes(stored.appearance as Appearance)
      ? (stored.appearance as Appearance)
      : 'system',
  )
  const panels = reactive<Record<PanelName, PanelState>>({
    asset: panelFrom(storedPanels.asset, STARTING_SIZES.asset),
    detail: panelFrom(storedPanels.detail, STARTING_SIZES.detail),
    lower: panelFrom(storedPanels.lower, STARTING_SIZES.lower),
  })

  watch(
    [appearance, panels],
    () => {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify({ appearance: appearance.value, panels }))
      } catch {
        // Storage that is full or switched off only loses the preference.
      }
    },
    { deep: true },
  )

  return { appearance, panels }
})
