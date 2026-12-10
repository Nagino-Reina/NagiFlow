export interface Pressed {
  key: string
  ctrlKey: boolean
  metaKey: boolean
  shiftKey: boolean
  altKey: boolean
}

/** What a key press asks of the history. Inside a text field the keys keep
 * the browser's own meaning for that field. */
export function historyKey(pressed: Pressed, inTextField: boolean): 'undo' | 'redo' | null {
  if (inTextField || pressed.altKey || !(pressed.ctrlKey || pressed.metaKey)) return null
  const key = pressed.key.toLowerCase()
  if (key === 'z') return pressed.shiftKey ? 'redo' : 'undo'
  if (key === 'y' && !pressed.shiftKey) return 'redo'
  return null
}

export function isTextField(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false
  return target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)
}
