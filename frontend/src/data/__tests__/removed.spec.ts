import { describe, expect, it } from 'vitest'

import type { RemovedItem } from '@/api'

import { dueWithin } from '../removed'
import { fileSize } from '../sizes'

function removedOn(date: string): RemovedItem {
  return {
    resource: 'assets',
    id: date,
    name: date,
    kind: 'audio',
    removed_at: `${date}T00:00:00Z`,
    deletes_at: null,
    size: 0,
    asks: true,
  }
}

describe('items a period deletes at the next check', () => {
  const items = [removedOn('2026-12-01'), removedOn('2026-12-06'), removedOn('2026-12-09')]
  const now = new Date('2026-12-10T12:00:00Z')

  it('are those removed at least that many days ago', () => {
    expect(dueWithin(items, 30, now)).toBe(0)
    expect(dueWithin(items, 7, now)).toBe(1)
    expect(dueWithin(items, 4, now)).toBe(2)
    expect(dueWithin(items, 1, now)).toBe(3)
  })
})

describe('size of a file in words', () => {
  it('uses the largest unit that keeps the number at 1 or more', () => {
    expect(fileSize(0)).toBe('0 B')
    expect(fileSize(1023)).toBe('1023 B')
    expect(fileSize(1024)).toBe('1 KB')
    expect(fileSize(48 * 1024 * 1024)).toBe('48 MB')
    expect(fileSize(1.2 * 1024 ** 3)).toBe('1.2 GB')
    expect(fileSize(260 * 1024 * 1024)).toBe('260 MB')
  })
})
