import { describe, expect, it } from 'vitest'

import {
  actionOfKey,
  afterAction,
  afterDrag,
  clampSize,
  largestSize,
  sidePanelsOverlay,
} from '../sizes'

const limits = { min: 200, max: 640 }

describe('size of a panel', () => {
  it('stays within its limits', () => {
    expect(clampSize(150, limits)).toBe(200)
    expect(clampSize(900, limits)).toBe(640)
    expect(clampSize(300.4, limits)).toBe(300)
  })

  it('is at most half the window, and never under the smallest size', () => {
    expect(largestSize(1280, 200)).toBe(640)
    expect(largestSize(901, 200)).toBe(450)
    expect(largestSize(300, 200)).toBe(200)
  })
})

describe('dragging a divider', () => {
  it('resizes within the limits', () => {
    expect(afterDrag({ size: 280, collapsed: false }, 40, limits)).toEqual({
      size: 320,
      collapsed: false,
    })
    expect(afterDrag({ size: 280, collapsed: false }, 1000, limits).size).toBe(640)
    expect(afterDrag({ size: 280, collapsed: false }, -100, limits)).toEqual({
      size: 200,
      collapsed: false,
    })
  })

  it('collapses the panel when dragged well under the smallest size and keeps its size', () => {
    expect(afterDrag({ size: 280, collapsed: false }, -181, limits)).toEqual({
      size: 280,
      collapsed: true,
    })
  })

  it('opens a collapsed panel from nothing', () => {
    expect(afterDrag({ size: 280, collapsed: true }, 50, limits).collapsed).toBe(true)
    expect(afterDrag({ size: 280, collapsed: true }, 260, limits)).toEqual({
      size: 260,
      collapsed: false,
    })
  })
})

describe('keys of a divider', () => {
  it('grow the panel towards the work area', () => {
    expect(actionOfKey('ArrowRight', 'vertical', false)).toBe('grow')
    expect(actionOfKey('ArrowLeft', 'vertical', false)).toBe('shrink')
    expect(actionOfKey('ArrowLeft', 'vertical', true)).toBe('grow')
    expect(actionOfKey('ArrowRight', 'vertical', true)).toBe('shrink')
    expect(actionOfKey('ArrowUp', 'horizontal', true)).toBe('grow')
    expect(actionOfKey('ArrowDown', 'horizontal', true)).toBe('shrink')
  })

  it('ignore the arrows of the other direction and other keys', () => {
    expect(actionOfKey('ArrowUp', 'vertical', false)).toBeNull()
    expect(actionOfKey('ArrowLeft', 'horizontal', true)).toBeNull()
    expect(actionOfKey('a', 'vertical', false)).toBeNull()
  })

  it('map Enter, Home and End', () => {
    expect(actionOfKey('Enter', 'vertical', false)).toBe('toggle')
    expect(actionOfKey('Home', 'horizontal', true)).toBe('smallest')
    expect(actionOfKey('End', 'horizontal', true)).toBe('largest')
  })

  it('move by one step and stop at the limits', () => {
    expect(afterAction({ size: 280, collapsed: false }, 'grow', limits).size).toBe(296)
    expect(afterAction({ size: 636, collapsed: false }, 'grow', limits).size).toBe(640)
    expect(afterAction({ size: 208, collapsed: false }, 'shrink', limits).size).toBe(200)
  })

  it('collapse and open again at the size the panel had', () => {
    const collapsed = afterAction({ size: 300, collapsed: false }, 'toggle', limits)
    expect(collapsed).toEqual({ size: 300, collapsed: true })
    expect(afterAction(collapsed, 'toggle', limits)).toEqual({ size: 300, collapsed: false })
    expect(afterAction(collapsed, 'grow', limits)).toEqual({ size: 300, collapsed: false })
    expect(afterAction(collapsed, 'shrink', limits)).toEqual(collapsed)
  })

  it('go to the smallest and the largest size', () => {
    expect(afterAction({ size: 300, collapsed: true }, 'smallest', limits)).toEqual({
      size: 200,
      collapsed: false,
    })
    expect(afterAction({ size: 300, collapsed: false }, 'largest', limits).size).toBe(640)
  })
})

describe('a narrow window', () => {
  it('lays the side panels over the work area when it would keep under 480 px', () => {
    expect(sidePanelsOverlay(1280, 280, 320)).toBe(false)
    expect(sidePanelsOverlay(1080, 280, 320)).toBe(false)
    expect(sidePanelsOverlay(1079, 280, 320)).toBe(true)
    expect(sidePanelsOverlay(900, 280, 320)).toBe(true)
  })
})
