import type { Action } from '@/api'

interface Translator {
  t(key: string, values?: Record<string, unknown>): string
  te(key: string): boolean
}

interface Summary {
  items?: { name?: string }[]
  count?: number
}

/** What an action did, in words: the message of its operation with the name
 * of what it acted on, and the name of the operation when it has no message. */
export function actionLabel(action: Action, { t, te }: Translator): string {
  const summary = action.summary as Summary
  const first = summary.items?.[0]?.name ?? ''
  const count = summary.count ?? 1
  const name = count > 1 ? t('history.several', { name: first, count }) : first
  const key = `operations.${action.operation}`
  return te(key) ? t(key, { name }) : `${action.operation} ${name}`.trim()
}
