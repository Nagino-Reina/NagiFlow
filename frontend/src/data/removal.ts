import { useI18n } from 'vue-i18n'

import { useMessages } from '@/stores/messages'

import { DATE } from './dates'

/** Reports a removal with the date of deletion and the offer to take it back. */
export function useRemovalMessage() {
  const { t, d } = useI18n()
  const { say } = useMessages()
  return (name: string, deletesAt: string | null | undefined, undo: () => unknown) =>
    say(
      deletesAt
        ? t('removal.dated', { name, date: d(new Date(deletesAt), DATE) })
        : t('removal.kept', { name }),
      undo,
    )
}
