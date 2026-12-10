<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useInfiniteQuery } from '@pinia/colada'
import { mdiDesktopClassic, mdiRobotOutline, mdiServerOutline } from '@mdi/js'

import { listActions } from '@/api'
import { DATE_AND_TIME } from '@/data/dates'
import { errorMessage } from '@/data/errors'
import { useProjectId } from '@/projects/current'

import { actionLabel } from './label'

/** The actions of the line of the screen, newest first: what each did, when,
 * and where it came from. */
const PAGE_SIZE = 50
const ORIGIN_ICONS: Record<string, string> = {
  screen: mdiDesktopClassic,
  assistant: mdiRobotOutline,
  backend: mdiServerOutline,
}

const i18n = useI18n()
const { t, te, d } = i18n
const projectId = useProjectId()

const list = useInfiniteQuery({
  key: () => ['actions', 'list', projectId.value ?? 'outside'],
  query: async ({ pageParam }) =>
    (
      await listActions({
        query: {
          ...(projectId.value === null
            ? { outside_projects: true }
            : { project_id: projectId.value }),
          page_size: PAGE_SIZE,
          page_token: pageParam ?? undefined,
        },
      })
    ).data,
  initialPageParam: null as string | null,
  getNextPageParam: (last) => last.next_page_token,
})
const actions = computed(() => (list.data.value?.pages ?? []).flatMap((page) => page.items))

const originName = (origin: string) => (te(`origins.${origin}`) ? t(`origins.${origin}`) : origin)
</script>

<template>
  <div class="history">
    <v-progress-linear v-if="list.isLoading.value" indeterminate />
    <v-alert v-if="list.error.value" type="error" variant="tonal" class="ma-2">
      {{ errorMessage(list.error.value, i18n) }}
    </v-alert>
    <p v-else-if="list.data.value && actions.length === 0" class="pa-3 text-body-small">
      {{ t('history.none') }}
    </p>
    <v-table v-else-if="actions.length > 0" fixed-header class="rows">
      <thead>
        <tr>
          <th scope="col">{{ t('history.what') }}</th>
          <th scope="col">{{ t('history.when') }}</th>
          <th scope="col">{{ t('history.origin') }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="action in actions" :key="action.id" :class="{ undone: action.undone }">
          <td>
            {{ actionLabel(action, i18n) }}
            <v-chip v-if="action.undone" size="x-small" class="ml-2">
              {{ t('history.undone') }}
            </v-chip>
          </td>
          <td class="text-no-wrap">{{ d(new Date(action.created_at), DATE_AND_TIME) }}</td>
          <td class="text-no-wrap">
            <v-icon :icon="ORIGIN_ICONS[action.origin] ?? mdiServerOutline" size="small" />
            {{ originName(action.origin) }}
          </td>
        </tr>
      </tbody>
    </v-table>
    <div v-if="list.hasNextPage.value" class="pa-2">
      <v-btn
        class="text-none"
        variant="text"
        :loading="list.isLoading.value"
        @click="list.loadNextPage()"
      >
        {{ t('history.older') }}
      </v-btn>
    </div>
  </div>
</template>

<style scoped>
.history {
  flex: 1 1 0;
  min-height: 0;
  overflow-y: auto;
}
.undone td:first-child {
  color: rgba(var(--v-theme-on-surface), var(--v-medium-emphasis-opacity));
}
</style>
