<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import { useMessagesStore, type Message } from '@/stores/messages'

const { t } = useI18n()
const messages = useMessagesStore()
</script>

<template>
  <v-snackbar-queue v-model="messages.queue" closable location="bottom start">
    <template #actions="{ item, props: close }">
      <v-btn
        v-if="(item as Message).undo"
        class="text-none"
        @click="
          () => {
            ;(item as Message).undo?.()
            ;(close.onClick as () => void)()
          }
        "
      >
        {{ t('history.undo') }}
      </v-btn>
      <v-btn class="text-none" v-bind="close" />
    </template>
  </v-snackbar-queue>
</template>
