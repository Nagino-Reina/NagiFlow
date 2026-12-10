<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import { useDialogsStore } from '@/stores/dialogs'

const { t } = useI18n()
const dialogs = useDialogsStore()
</script>

<template>
  <v-dialog
    :model-value="dialogs.question !== null"
    max-width="480"
    @update:model-value="dialogs.question?.answer(false)"
  >
    <v-card v-if="dialogs.question" :title="dialogs.question.title">
      <v-card-text>
        <p>{{ dialogs.question.body }}</p>
        <ul v-if="dialogs.question.items?.length" class="mt-2 ml-5">
          <li v-for="item in dialogs.question.items" :key="item">{{ item }}</li>
        </ul>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn class="text-none" autofocus @click="dialogs.question.answer(false)">
          {{ t('common.cancel') }}
        </v-btn>
        <v-btn
          class="text-none"
          color="error"
          variant="flat"
          @click="dialogs.question.answer(true)"
        >
          {{ dialogs.question.action }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
