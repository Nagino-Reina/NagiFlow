<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<template>
  <v-footer
    app
    height="28"
    border="t"
    class="text-body-small px-3"
    :aria-label="t('regions.statusBar')"
  >
    <slot name="resources" />
    <v-spacer />
    <slot name="tasks" />
  </v-footer>
</template>
