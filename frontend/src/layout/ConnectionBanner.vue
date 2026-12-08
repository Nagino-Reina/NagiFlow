<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { mdiAlertCircle } from '@mdi/js'

import { useConnectionStore } from '@/stores/connection'

const { t } = useI18n()
const connection = useConnectionStore()
</script>

<template>
  <div role="status">
    <v-banner
      v-if="connection.state === 'lost'"
      color="error"
      :icon="mdiAlertCircle"
      lines="one"
      :text="t('connection.lost')"
    />
  </div>
</template>
