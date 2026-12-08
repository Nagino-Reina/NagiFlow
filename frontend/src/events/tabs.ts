export const UNANSWERED_ALLOWED = 2

/** The tabs a shared worker sends to. A message port gives no sign when its
 * tab closes, so each tab is asked at intervals whether it is still there and
 * is dropped once it has left that many questions in a row unanswered. */
export class TabList<Tab> {
  private unanswered = new Map<Tab, number>()

  get tabs(): Tab[] {
    return [...this.unanswered.keys()]
  }

  join(tab: Tab): void {
    this.unanswered.set(tab, 0)
  }

  leave(tab: Tab): void {
    this.unanswered.delete(tab)
  }

  /** Records an answer. False when the tab had been dropped, which means it
   * missed what was sent since; it is taken back in. */
  answered(tab: Tab): boolean {
    const known = this.unanswered.has(tab)
    this.unanswered.set(tab, 0)
    return known
  }

  /** Drops the tabs that stayed silent and returns those to ask now. */
  toAsk(): Tab[] {
    for (const [tab, count] of this.unanswered) {
      if (count >= UNANSWERED_ALLOWED) this.unanswered.delete(tab)
      else this.unanswered.set(tab, count + 1)
    }
    return this.tabs
  }
}
