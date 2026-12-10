<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { getSettings, listRemovedItems, updateSettings } from '@/api'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'
import { dueWithin } from '@/data/removed'

/** Whether removed content is deleted for good after a period, and how long
 * the period is. */
const DEFAULT_DAYS = 30

const i18n = useI18n()
const { t } = i18n
const refresh = useRefresh()

const settings = useQuery({ key: ['settings'], query: async () => (await getSettings()).data })
const removed = useQuery({
  key: ['removed-items'],
  query: async () => (await listRemovedItems()).data,
})

const days = computed(() => settings.data.value?.removal_period_days ?? null)
const draft = ref('')
const focused = ref(false)
const error = ref('')

watch(
  days,
  (current) => {
    if (!focused.value) draft.value = current === null ? '' : String(current)
  },
  { immediate: true },
)

const typedDays = computed(() => {
  const typed = Number(draft.value)
  return draft.value.trim() !== '' && Number.isInteger(typed) && typed >= 1 ? typed : null
})

function dueAt(period: number | null): number {
  return period === null ? 0 : dueWithin(removed.data.value?.items ?? [], period, new Date())
}
/** How many items the period being typed deletes that the one in force does not. */
const newlyDue = computed(() => {
  if (typedDays.value === null || (days.value !== null && typedDays.value >= days.value)) return 0
  return dueAt(typedDays.value) - dueAt(days.value)
})

async function save(period: number | null) {
  if (period === days.value) return
  try {
    await updateSettings({ body: { removal_period_days: period } })
    error.value = ''
    refresh('settings', 'removed-items', 'actions')
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}

function commitDays() {
  if (days.value === null) return
  if (typedDays.value === null) draft.value = String(days.value)
  else void save(typedDays.value)
}

function onBlur() {
  focused.value = false
  commitDays()
}
</script>

<template>
  <section class="removal">
    <h2 class="text-title-medium mb-2">{{ t('settings.tool.removal') }}</h2>
    <v-progress-linear v-if="settings.isLoading.value" indeterminate />
    <v-alert v-if="settings.error.value" type="error" variant="tonal" class="mb-4">
      {{ errorMessage(settings.error.value, i18n) }}
    </v-alert>
    <template v-if="settings.data.value">
      <v-switch
        :model-value="days !== null"
        :label="t('settings.tool.removalOn')"
        color="primary"
        hide-details
        @update:model-value="save($event ? (typedDays ?? DEFAULT_DAYS) : null)"
      />
      <v-text-field
        v-if="days !== null"
        v-model="draft"
        class="days mt-2"
        type="number"
        min="1"
        step="1"
        :label="t('settings.tool.removalDays')"
        :suffix="t('settings.tool.days')"
        :hint="newlyDue > 0 ? t('settings.tool.removalDue', { count: newlyDue }) : undefined"
        :persistent-hint="newlyDue > 0"
        :error-messages="error"
        hide-details="auto"
        @focus="focused = true"
        @blur="onBlur"
        @keydown.enter="commitDays"
      />
      <p v-else class="text-body-small text-medium-emphasis">
        {{ t('removed.keptUntilDeleted') }}
      </p>
      <p v-if="days === null && error" class="text-body-small text-error">{{ error }}</p>
    </template>
  </section>
</template>

<style scoped>
.removal {
  max-width: 480px;
}
.days {
  max-width: 240px;
}
</style>
