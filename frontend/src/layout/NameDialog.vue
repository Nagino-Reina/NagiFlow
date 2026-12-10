<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { useDialogsStore } from '@/stores/dialogs'

const { t } = useI18n()
const dialogs = useDialogsStore()
const name = ref('')

watch(
  () => dialogs.nameQuestion,
  (asked) => (name.value = asked?.initial ?? ''),
)

function submit() {
  const given = name.value.trim()
  if (given) dialogs.nameQuestion?.answer(given)
}
</script>

<template>
  <v-dialog
    :model-value="dialogs.nameQuestion !== null"
    max-width="420"
    @update:model-value="dialogs.nameQuestion?.answer(null)"
  >
    <v-card v-if="dialogs.nameQuestion" :title="dialogs.nameQuestion.title">
      <v-form @submit.prevent="submit">
        <v-card-text>
          <v-text-field
            v-model="name"
            :label="dialogs.nameQuestion.label"
            autofocus
            hide-details
            maxlength="200"
          />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn class="text-none" @click="dialogs.nameQuestion.answer(null)">
            {{ t('common.cancel') }}
          </v-btn>
          <v-btn
            class="text-none"
            color="primary"
            variant="flat"
            type="submit"
            :disabled="!name.trim()"
          >
            {{ dialogs.nameQuestion.action }}
          </v-btn>
        </v-card-actions>
      </v-form>
    </v-card>
  </v-dialog>
</template>
