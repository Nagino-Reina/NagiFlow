<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'
import { mdiRedo, mdiUndo } from '@mdi/js'

import { getUndoState, redoAction, undoAction } from '@/api'
import { useRefresh } from '@/data/refresh'
import { historyKey, isTextField } from '@/history/keys'
import { actionLabel } from '@/history/label'
import { useProjectId } from '@/projects/current'
import { useMessages } from '@/stores/messages'

const i18n = useI18n()
const { t, te } = i18n
const projectId = useProjectId()
const { say, fail } = useMessages()
const refresh = useRefresh()

const state = useQuery({
  key: () => ['actions', 'undo-state', projectId.value ?? 'outside'],
  query: async () =>
    (await getUndoState({ query: { project_id: projectId.value ?? undefined } })).data,
})

const titles = computed(() => {
  const { undo, redo } = state.data.value ?? {}
  return {
    undo: undo ? t('history.undoWhat', { what: actionLabel(undo, i18n) }) : t('history.noUndo'),
    redo: redo ? t('history.redoWhat', { what: actionLabel(redo, i18n) }) : t('history.noRedo'),
  }
})

async function apply(which: 'undo' | 'redo') {
  const action = state.data.value?.[which]
  if (!action) return
  try {
    const call = which === 'undo' ? undoAction : redoAction
    const applied = (await call({ path: { id: action.id } })).data
    if (applied.skipped.length > 0) {
      const members = [...new Set(applied.skipped.map((skipped) => skipped.member ?? ''))]
        .filter(Boolean)
        .map((member) => (te(`members.${member}`) ? t(`members.${member}`) : member))
      say(t('history.skipped', { members: members.join('、') }))
    }
  } catch (error) {
    fail(error)
  }
  refresh('actions')
}

function onKeydown(event: KeyboardEvent) {
  const asked = historyKey(event, isTextField(event.target))
  if (asked === null) return
  event.preventDefault()
  void apply(asked)
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <v-btn
    :icon="mdiUndo"
    size="small"
    :disabled="!state.data.value?.undo"
    :title="titles.undo"
    :aria-label="titles.undo"
    @click="apply('undo')"
  />
  <v-btn
    :icon="mdiRedo"
    size="small"
    :disabled="!state.data.value?.redo"
    :title="titles.redo"
    :aria-label="titles.redo"
    @click="apply('redo')"
  />
</template>
