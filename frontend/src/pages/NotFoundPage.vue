<script setup lang="ts">
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<template>
  <main class="pa-6">
    <h1 class="text-title-large mb-2">{{ t('notFound.title') }}</h1>
    <p class="mb-4">{{ t('notFound.body') }}</p>
    <v-btn class="text-none" color="primary" :to="{ name: 'home' }">{{ t('notFound.home') }}</v-btn>
  </main>
</template>
