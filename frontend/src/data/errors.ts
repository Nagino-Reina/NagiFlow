import type { Problem } from '@/api'

interface Translator {
  t(key: string, values?: Record<string, unknown>): string
  te(key: string): boolean
}

export function isProblem(value: unknown): value is Problem {
  if (typeof value !== 'object' || value === null) return false
  const candidate = value as Record<string, unknown>
  return (
    typeof candidate.code === 'string' &&
    typeof candidate.title === 'string' &&
    typeof candidate.status === 'number'
  )
}

/** The text shown for a failed request: the translated message of its code,
 * and what the backend wrote when the interface has no message for the code. */
export function errorMessage(error: unknown, { t, te }: Translator): string {
  if (!isProblem(error)) return t('errors.unreachable')
  const key = `errors.${error.code}`
  if (te(key)) return t(key, { status: error.status, detail: error.detail ?? '' })
  return error.detail ? t('errors.untranslated', { ...error }) : error.title
}
