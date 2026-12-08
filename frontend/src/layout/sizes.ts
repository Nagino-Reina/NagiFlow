export interface PanelState {
  size: number
  collapsed: boolean
}

export interface Limits {
  min: number
  max: number
}

export type Orientation = 'vertical' | 'horizontal'
export type DividerAction = 'grow' | 'shrink' | 'toggle' | 'smallest' | 'largest'

export const STARTING_SIZES = { asset: 280, detail: 320, lower: 240 } as const
export const SMALLEST_WIDTH = 200
export const SMALLEST_HEIGHT = 120
export const WORK_AREA_WIDTH_KEPT = 480
export const KEY_STEP = 16

export function clampSize(value: number, { min, max }: Limits): number {
  return Math.max(min, Math.min(max, Math.round(value)))
}

export function largestSize(windowExtent: number, smallest: number): number {
  return Math.max(smallest, Math.floor(windowExtent / 2))
}

/** A drag that ends well under the smallest size collapses the panel. */
export function afterDrag(start: PanelState, delta: number, limits: Limits): PanelState {
  const wanted = (start.collapsed ? 0 : start.size) + delta
  if (wanted < limits.min / 2) return { size: start.size, collapsed: true }
  return { size: clampSize(wanted, limits), collapsed: false }
}

/** The panel lies after its divider when it is to the right of it or below it. */
export function actionOfKey(
  key: string,
  orientation: Orientation,
  panelAfter: boolean,
): DividerAction | null {
  const [before, after] =
    orientation === 'vertical' ? ['ArrowLeft', 'ArrowRight'] : ['ArrowUp', 'ArrowDown']
  if (key === 'Enter') return 'toggle'
  if (key === 'Home') return 'smallest'
  if (key === 'End') return 'largest'
  if (key === after) return panelAfter ? 'shrink' : 'grow'
  if (key === before) return panelAfter ? 'grow' : 'shrink'
  return null
}

export function afterAction(state: PanelState, action: DividerAction, limits: Limits): PanelState {
  switch (action) {
    case 'toggle':
      return { size: clampSize(state.size, limits), collapsed: !state.collapsed }
    case 'smallest':
      return { size: limits.min, collapsed: false }
    case 'largest':
      return { size: limits.max, collapsed: false }
    case 'grow':
      if (state.collapsed) return { size: clampSize(state.size, limits), collapsed: false }
      return { size: clampSize(state.size + KEY_STEP, limits), collapsed: false }
    case 'shrink':
      if (state.collapsed) return state
      return { size: clampSize(state.size - KEY_STEP, limits), collapsed: false }
  }
}

/** Whether the side panels lie over the work area instead of beside it. */
export function sidePanelsOverlay(windowWidth: number, asset: number, detail: number): boolean {
  return windowWidth - asset - detail < WORK_AREA_WIDTH_KEPT
}
