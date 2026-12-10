import { describe, expect, it } from 'vitest'

import { placeChange, placeFromKey, placeKey, placeOf } from '../scope'
import {
  importedIds,
  isSettled,
  kindOf,
  nameOf,
  newRow,
  nextToSend,
  percentSent,
  type UploadRow,
  type UploadState,
} from '../uploads'

const place = { scope: 'global' } as const

function row(key: number, state: UploadState, assetId: string | null = null): UploadRow {
  return { ...newRow(key, new File(['12345678'], `file-${key}.wav`), place), state, assetId }
}

describe('a file that is dropped', () => {
  it('is named after the file and gets its kind from the extension', () => {
    const made = newRow(1, new File(['x'], 'interview-04.WAV'), place)
    expect(made).toMatchObject({ name: 'interview-04', kind: 'audio', state: 'waiting', sent: 0 })
    expect(kindOf('chapter-03.txt')).toBe('text')
    expect(kindOf('voice.pth')).toBe('model')
    expect(kindOf('picture.xyz')).toBe('other')
    expect(kindOf('no-extension')).toBe('other')
  })

  it('keeps a name that starts with a dot or has several dots', () => {
    expect(nameOf('.hidden')).toBe('.hidden')
    expect(nameOf('take.2.wav')).toBe('take.2')
  })
})

describe('the queue of uploads', () => {
  it('starts the oldest waiting rows up to the number sent together', () => {
    const rows = [row(1, 'sending'), row(2, 'waiting'), row(3, 'waiting'), row(4, 'waiting')]
    expect(nextToSend(rows, 3).map((next) => next.key)).toEqual([2, 3])
    expect(nextToSend(rows, 1)).toEqual([])
  })

  it('is settled when every row is done or failed', () => {
    expect(isSettled([row(1, 'done'), row(2, 'failed')])).toBe(true)
    expect(isSettled([row(1, 'done'), row(2, 'sending')])).toBe(false)
    expect(isSettled([row(1, 'waiting')])).toBe(false)
  })

  it('names the assets of the rows that are done', () => {
    expect(importedIds([row(1, 'done', 'a'), row(2, 'failed'), row(3, 'done', 'c')])).toEqual([
      'a',
      'c',
    ])
  })

  it('reports how much of a file was sent', () => {
    expect(percentSent({ ...row(1, 'sending'), sent: 4 })).toBe(50)
    expect(percentSent(row(1, 'done'))).toBe(100)
    expect(percentSent({ ...newRow(1, new File([], 'empty.txt'), place), state: 'sending' })).toBe(0)
  })
})

describe('the place assets belong to', () => {
  it('is the open project for the choice of this place, and global without one', () => {
    expect(placeOf('here', 'p1')).toEqual({ scope: 'project', project_id: 'p1' })
    expect(placeOf('here', null)).toEqual({ scope: 'global' })
    expect(placeOf('global', 'p1')).toEqual({ scope: 'global' })
    expect(placeOf('c1', 'p1')).toEqual({ scope: 'character', character_id: 'c1' })
  })

  it('survives being written as a key', () => {
    for (const given of [
      { scope: 'global' } as const,
      { scope: 'project', project_id: 'p1' } as const,
      { scope: 'character', character_id: 'c1' } as const,
    ]) {
      expect(placeFromKey(placeKey(given))).toEqual(given)
    }
  })

  it('clears the identifier the new scope does not use', () => {
    expect(placeChange({ scope: 'character', character_id: 'c1' })).toEqual({
      scope: 'character',
      project_id: null,
      character_id: 'c1',
    })
    expect(placeChange({ scope: 'global' })).toEqual({
      scope: 'global',
      project_id: null,
      character_id: null,
    })
  })
})
