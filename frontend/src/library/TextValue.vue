<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { VTextarea } from 'vuetify/components/VTextarea'
import { VTextField } from 'vuetify/components/VTextField'

import { errorMessage } from '@/data/errors'

/** A text value changed in place: saved when the field is left or Enter is
 * pressed. What was typed stays when saving fails, with the reason under it. */
const props = defineProps<{
  label: string
  value: string | null
  /** The assets shown have different values. */
  several?: boolean
  /** An empty field is not saved; the value returns. */
  required?: boolean
  multiline?: boolean
  hint?: string
  save: (value: string | null) => Promise<unknown>
}>()

const i18n = useI18n()
const { t } = i18n

const draft = ref('')
const focused = ref(false)
const error = ref('')
const field = ref<{ focus: () => void } | null>(null)

watch(
  () => [props.value, props.several],
  () => {
    if (focused.value) return
    draft.value = props.value ?? ''
    error.value = ''
  },
  { immediate: true },
)

async function commit() {
  const given = draft.value.trim()
  if (given === (props.value ?? '')) return
  if (given === '' && props.required) {
    draft.value = props.value ?? ''
    return
  }
  try {
    await props.save(given === '' ? null : given)
    error.value = ''
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}

function onEnter(event: KeyboardEvent) {
  if (event.shiftKey || event.isComposing) return
  event.preventDefault()
  void commit()
}

function onBlur() {
  focused.value = false
  void commit()
}

defineExpose({ focus: () => field.value?.focus() })
</script>

<template>
  <component
    :is="multiline ? VTextarea : VTextField"
    ref="field"
    v-model="draft"
    :label="label"
    :placeholder="several ? t('detail.severalValues') : undefined"
    :persistent-placeholder="several"
    :hint="hint"
    :persistent-hint="Boolean(hint)"
    :error-messages="error"
    :rows="multiline ? 1 : undefined"
    :auto-grow="multiline || undefined"
    :max-rows="multiline ? 8 : undefined"
    hide-details="auto"
    @focus="focused = true"
    @blur="onBlur"
    @keydown.enter="onEnter"
  />
</template>
