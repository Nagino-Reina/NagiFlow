<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { mdiContentCopy } from '@mdi/js'

import type { Asset } from '@/api'
import { DATE_AND_TIME } from '@/data/dates'
import { fileSize } from '@/data/sizes'
import { useMessagesStore } from '@/stores/messages'

/** What is known of an asset's file. */
const props = defineProps<{ asset: Asset }>()

const { t, d, n } = useI18n()
const messages = useMessagesStore()

async function copyHash() {
  if (!props.asset.sha256) return
  try {
    await navigator.clipboard.writeText(props.asset.sha256)
    messages.say(t('file.hashCopied'))
  } catch {
    messages.fail(t('file.hashNotCopied'))
  }
}
</script>

<template>
  <v-alert v-if="asset.missing" type="warning" variant="tonal" density="compact" class="mb-2">
    {{ t('assets.missing') }}
  </v-alert>
  <dl class="facts text-body-small">
    <dt>{{ t('file.kind') }}</dt>
    <dd>{{ t(`kinds.${asset.kind}`) }}</dd>
    <template v-if="asset.format ?? asset.extension">
      <dt>{{ t('file.format') }}</dt>
      <dd>{{ asset.format ?? asset.extension }}</dd>
    </template>
    <template v-if="asset.size !== null">
      <dt>{{ t('file.size') }}</dt>
      <dd>{{ fileSize(asset.size, n) }}</dd>
    </template>
    <dt>{{ t('file.added') }}</dt>
    <dd>{{ d(new Date(asset.created_at), DATE_AND_TIME) }}</dd>
    <template v-if="asset.sha256">
      <dt>{{ t('file.hash') }}</dt>
      <dd class="hash">
        <code class="text-truncate">{{ asset.sha256 }}</code>
        <v-btn
          :icon="mdiContentCopy"
          size="x-small"
          variant="text"
          :title="t('file.copyHash')"
          :aria-label="t('file.copyHash')"
          @click="copyHash"
        />
      </dd>
    </template>
  </dl>
</template>

<style scoped>
.facts {
  display: grid;
  grid-template-columns: max-content minmax(0, 1fr);
  gap: 4px 12px;
  margin: 0;
}
dt {
  color: rgba(var(--v-theme-on-surface), var(--v-medium-emphasis-opacity));
}
dd {
  margin: 0;
  min-width: 0;
  overflow-wrap: anywhere;
}
.hash {
  display: flex;
  align-items: center;
  gap: 4px;
}
</style>
