import { describe, expect, it } from 'vitest'

import type { Asset } from '@/api'

import { changeForOne, setChange, sharedSet, sharedValue } from '../shared'

describe('a value of several assets', () => {
  it('is the value when all have it', () => {
    expect(sharedValue(['x', 'x'])).toEqual({ value: 'x', several: false })
    expect(sharedValue([null, null])).toEqual({ value: null, several: false })
    expect(sharedValue([false, false])).toEqual({ value: false, several: false })
  })

  it('is marked as several when they differ, also from an empty one', () => {
    expect(sharedValue(['x', 'y'])).toEqual({ value: null, several: true })
    expect(sharedValue(['x', null])).toEqual({ value: null, several: true })
    expect(sharedValue([true, false]).several).toBe(true)
  })
})

describe('a set of several assets', () => {
  it('separates what all have from what some have', () => {
    expect(sharedSet([['raw', 'author'], ['raw'], ['raw', 'draft']])).toEqual({
      all: ['raw'],
      some: ['author', 'draft'],
    })
  })

  it('has everything in common for one asset', () => {
    expect(sharedSet([['raw', 'author']])).toEqual({ all: ['raw', 'author'], some: [] })
  })
})

describe('change of a set', () => {
  const shown = { all: ['raw'], some: ['author'] }

  it('adds a name that was typed and leaves the others', () => {
    expect(setChange(shown, ['raw', 'author', 'new'])).toEqual({ add: ['new'], remove: [] })
  })

  it('takes a name from all, whether all or some had it', () => {
    expect(setChange(shown, ['raw'])).toEqual({ add: [], remove: ['author'] })
    expect(setChange(shown, ['author'])).toEqual({ add: [], remove: ['raw'] })
  })
})

describe('a change sent for one asset', () => {
  const asset = { tags: ['raw', 'author'], group_ids: ['g1'] } as Asset

  it('sends the sets whole', () => {
    expect(changeForOne(asset, { add_tags: ['new'], remove_tags: ['raw'] })).toEqual({
      tags: ['author', 'new'],
    })
    expect(changeForOne(asset, { add_group_ids: ['g2'], remove_group_ids: [] })).toEqual({
      group_ids: ['g1', 'g2'],
    })
  })

  it('passes other values on and leaves the sets out', () => {
    expect(changeForOne(asset, { source: 'Recorded', protected: true })).toEqual({
      source: 'Recorded',
      protected: true,
    })
  })
})
