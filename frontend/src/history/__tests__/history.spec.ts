import { describe, expect, it } from 'vitest'

import type { Action } from '@/api'
import { i18n } from '@/plugins/i18n'

import { historyKey } from '../keys'
import { actionLabel } from '../label'

const none = { ctrlKey: false, metaKey: false, shiftKey: false, altKey: false }

describe('keys of undo and redo', () => {
  it('undoes with Ctrl+Z and redoes with Ctrl+Y and Ctrl+Shift+Z', () => {
    expect(historyKey({ ...none, key: 'z', ctrlKey: true }, false)).toBe('undo')
    expect(historyKey({ ...none, key: 'y', ctrlKey: true }, false)).toBe('redo')
    expect(historyKey({ ...none, key: 'Z', ctrlKey: true, shiftKey: true }, false)).toBe('redo')
    expect(historyKey({ ...none, key: 'z', metaKey: true }, false)).toBe('undo')
  })

  it('leaves the keys to a text field', () => {
    expect(historyKey({ ...none, key: 'z', ctrlKey: true }, true)).toBeNull()
  })

  it('takes no other key', () => {
    expect(historyKey({ ...none, key: 'z' }, false)).toBeNull()
    expect(historyKey({ ...none, key: 'z', ctrlKey: true, altKey: true }, false)).toBeNull()
    expect(historyKey({ ...none, key: 'x', ctrlKey: true }, false)).toBeNull()
  })
})

describe('what an action did, in words', () => {
  const action: Action = {
    id: 1,
    operation: 'update_asset',
    origin: 'screen',
    summary: { resource: 'assets', items: [{ id: 'a', name: 'interview-01' }], count: 1 },
    undone: false,
    can_undo: true,
    created_at: '2026-12-08T00:00:00Z',
  }

  it('names the one thing it acted on', () => {
    expect(actionLabel(action, i18n.global)).toContain('interview-01')
    expect(actionLabel(action, i18n.global)).not.toContain('update_asset')
  })

  it('says how many when it acted on several', () => {
    const several = { ...action, operation: 'update_assets' }
    several.summary = { ...action.summary, count: 12 }
    expect(actionLabel(several, i18n.global)).toContain('12')
  })

  it('falls back on the name of an operation that has no message', () => {
    expect(actionLabel({ ...action, operation: 'trim_audio' }, i18n.global)).toBe(
      'trim_audio interview-01',
    )
  })
})
