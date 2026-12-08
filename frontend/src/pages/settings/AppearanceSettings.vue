<script setup lang="ts">
import { useI18n } from 'vue-i18n'

import { usePreferencesStore, type Appearance } from '@/stores/preferences'

const { t } = useI18n()
const preferences = usePreferencesStore()
const choices: Appearance[] = ['system', 'light', 'dark']
</script>

<template>
  <v-radio-group v-model="preferences.appearance" :aria-label="t('settings.appearance.label')">
    <v-radio
      v-for="choice in choices"
      :key="choice"
      :value="choice"
      :label="t(`settings.appearance.${choice}`)"
    />
  </v-radio-group>
</template>
