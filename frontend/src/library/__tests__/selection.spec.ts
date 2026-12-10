import { describe, expect, it } from 'vitest'

import { afterClick, menuTargets } from '../selection'

const order = ['a', 'b', 'c', 'd', 'e']
const plain = { ctrl: false, shift: false }
const ctrl = { ctrl: true, shift: false }
const shift = { ctrl: false, shift: true }

describe('highlight after a click', () => {
  it('is the row alone on a plain click', () => {
    expect(afterClick(order, { ids: ['a', 'b'], anchor: 'a' }, 'd', plain)).toEqual({
      ids: ['d'],
      anchor: 'd',
    })
  })

  it('adds a row with Ctrl and takes it away again', () => {
    const added = afterClick(order, { ids: ['a'], anchor: 'a' }, 'c', ctrl)
    expect(added).toEqual({ ids: ['a', 'c'], anchor: 'c' })
    expect(afterClick(order, added, 'a', ctrl)).toEqual({ ids: ['c'], anchor: 'a' })
  })

  it('takes the rows from the anchor to the row with Shift, in either direction', () => {
    expect(afterClick(order, { ids: ['b'], anchor: 'b' }, 'd', shift).ids).toEqual(['b', 'c', 'd'])
    expect(afterClick(order, { ids: ['d'], anchor: 'd' }, 'b', shift).ids).toEqual(['b', 'c', 'd'])
  })

  it('keeps the anchor through repeated ranges', () => {
    const first = afterClick(order, { ids: ['b'], anchor: 'b' }, 'e', shift)
    const second = afterClick(order, first, 'a', shift)
    expect(second).toEqual({ ids: ['a', 'b'], anchor: 'b' })
  })

  it('adds a range to the rows already highlighted with Ctrl and Shift', () => {
    const current = { ids: ['a', 'c'], anchor: 'c' }
    expect(afterClick(order, current, 'e', { ctrl: true, shift: true }).ids).toEqual([
      'a',
      'c',
      'd',
      'e',
    ])
  })

  it('highlights the row alone when Shift has no anchor in the list', () => {
    expect(afterClick(order, { ids: [], anchor: null }, 'c', shift)).toEqual({
      ids: ['c'],
      anchor: 'c',
    })
    expect(afterClick(order, { ids: ['x'], anchor: 'x' }, 'c', shift).ids).toEqual(['c'])
  })
})

describe('what the menu of a row acts on', () => {
  it('is every highlighted row when the row is one of them', () => {
    expect(menuTargets(['a', 'b'], 'b')).toEqual(['a', 'b'])
  })

  it('is the row alone when it is not highlighted', () => {
    expect(menuTargets(['a', 'b'], 'c')).toEqual(['c'])
  })
})
