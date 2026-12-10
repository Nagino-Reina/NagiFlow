import { describe, expect, it } from 'vitest'

import { afterOpening, byLastOpened, lastOpened, OPENED_KEPT } from '../opened'

describe('order in which projects were opened', () => {
  it('puts the project that is opened first, once', () => {
    expect(afterOpening(['a', 'b', 'c'], 'c')).toEqual(['c', 'a', 'b'])
    expect(afterOpening([], 'a')).toEqual(['a'])
  })

  it('forgets the oldest beyond what it keeps', () => {
    const full = Array.from({ length: OPENED_KEPT }, (_, index) => `p${index}`)
    const order = afterOpening(full, 'new')
    expect(order).toHaveLength(OPENED_KEPT)
    expect(order[0]).toBe('new')
    expect(order).not.toContain(`p${OPENED_KEPT - 1}`)
  })

  it('lists the projects by it, and those never opened after them as given', () => {
    const projects = [{ id: 'new' }, { id: 'a' }, { id: 'newer' }, { id: 'b' }]
    expect(byLastOpened(projects, ['b', 'gone', 'a']).map((project) => project.id)).toEqual([
      'b',
      'a',
      'new',
      'newer',
    ])
  })

  it('leads to the project opened before one that no longer exists', () => {
    expect(lastOpened(['gone', 'a', 'b'], ['b', 'a'])).toBe('a')
    expect(lastOpened(['gone'], ['a'])).toBeNull()
    expect(lastOpened([], [])).toBeNull()
  })
})
