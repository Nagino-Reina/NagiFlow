import { describe, expect, it } from 'vitest'

import { TabList } from '../tabs'

describe('tabs of the shared worker', () => {
  it('keeps a tab that answers and drops one that left two questions unanswered', () => {
    const tabs = new TabList<string>()
    tabs.join('open')
    tabs.join('closed')

    expect(tabs.toAsk()).toEqual(['open', 'closed'])
    expect(tabs.answered('open')).toBe(true)
    expect(tabs.toAsk()).toEqual(['open', 'closed'])
    expect(tabs.answered('open')).toBe(true)
    expect(tabs.toAsk()).toEqual(['open'])
    expect(tabs.tabs).toEqual(['open'])
  })

  it('drops a tab at once when it says it leaves', () => {
    const tabs = new TabList<string>()
    tabs.join('a')
    tabs.join('b')
    tabs.leave('a')
    expect(tabs.tabs).toEqual(['b'])
  })

  it('takes back a dropped tab that answers late and reports that it missed events', () => {
    const tabs = new TabList<string>()
    tabs.join('slow')
    tabs.toAsk()
    tabs.toAsk()
    expect(tabs.toAsk()).toEqual([])
    expect(tabs.answered('slow')).toBe(false)
    expect(tabs.tabs).toEqual(['slow'])
    expect(tabs.answered('slow')).toBe(true)
  })
})
