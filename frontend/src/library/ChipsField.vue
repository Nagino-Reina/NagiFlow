<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

import { errorMessage } from '@/data/errors'

import { setChange, type SharedSet } from './shared'

/** Names on the assets shown, as chips. A name typed that does not exist is
 * made. One that only some of the assets have is faded: a click gives it to
 * the rest, and its ✕ takes it from all. */
const props = defineProps<{
  label: string
  shown: SharedSet
  /** The names that exist, offered while typing. */
  known: string[]
  save: (change: { add: string[]; remove: string[] }) => Promise<unknown>
}>()

const i18n = useI18n()
const { t } = i18n
const error = ref('')

const names = computed(() => [...props.shown.all, ...props.shown.some])

async function apply(change: { add: string[]; remove: string[] }) {
  if (change.add.length === 0 && change.remove.length === 0) return
  try {
    await props.save(change)
    error.value = ''
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}

function onUpdate(wanted: readonly unknown[]) {
  const given = [...new Set(wanted.map((name) => String(name).trim()).filter(Boolean))]
  void apply(setChange(props.shown, given))
}

function giveToRest(name: string) {
  if (props.shown.some.includes(name)) void apply({ add: [name], remove: [] })
}
</script>

<template>
  <v-combobox
    :model-value="names"
    :items="known"
    :label="label"
    :error-messages="error"
    multiple
    chips
    closable-chips
    hide-selected
    hide-details="auto"
    @update:model-value="onUpdate"
  >
    <template #chip="{ props: chip, item }">
      <v-chip
        v-bind="chip"
        size="small"
        :class="{ faded: shown.some.includes(item) }"
        :title="shown.some.includes(item) ? t('detail.onSome') : undefined"
        @click="giveToRest(item)"
      >
        {{ item }}
      </v-chip>
    </template>
  </v-combobox>
</template>

<style scoped>
.faded {
  opacity: 0.55;
  border: 1px dashed currentColor;
}
</style>
