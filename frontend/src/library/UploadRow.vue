<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { mdiCheck, mdiClose, mdiRefresh } from '@mdi/js'

import { errorMessage } from '@/data/errors'

import { KIND_ICONS } from './kinds'
import { percentSent, type UploadRow } from './uploads'

/** A file on its way in: how far it is, and the reason when it failed. */
const props = defineProps<{ row: UploadRow }>()
const emit = defineEmits<{ giveUp: []; sendAgain: [] }>()

const i18n = useI18n()
const { t } = i18n
const percent = computed(() => percentSent(props.row))
</script>

<template>
  <div class="upload">
    <div class="line">
      <v-icon :icon="KIND_ICONS[row.kind]" size="small" />
      <span class="name text-truncate">{{ row.name }}</span>
      <template v-if="row.state === 'done'">
        <v-icon :icon="mdiCheck" size="small" color="success" :aria-label="t('uploads.done')" />
      </template>
      <template v-else-if="row.state === 'failed'">
        <v-btn
          :icon="mdiRefresh"
          size="x-small"
          variant="text"
          :title="t('uploads.sendAgain')"
          :aria-label="t('uploads.sendAgainFor', { name: row.name })"
          @click="emit('sendAgain')"
        />
      </template>
      <template v-else>
        <v-progress-linear
          class="bar"
          :model-value="percent"
          :indeterminate="row.state === 'sending' && percent === 100"
          :aria-label="t('uploads.progress', { name: row.name })"
        />
        <span class="percent text-body-small">{{ t('uploads.percent', { percent }) }}</span>
      </template>
      <v-btn
        v-if="row.state !== 'done'"
        :icon="mdiClose"
        size="x-small"
        variant="text"
        :title="t('uploads.giveUp')"
        :aria-label="t('uploads.giveUpFor', { name: row.name })"
        @click="emit('giveUp')"
      />
    </div>
    <p v-if="row.state === 'failed'" class="reason text-body-small text-error" role="alert">
      {{ errorMessage(row.problem, i18n) }}
    </p>
  </div>
</template>

<style scoped>
.upload {
  padding: 0 4px 0 12px;
}
.line {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 32px;
}
.name {
  flex: 1 1 0;
  min-width: 0;
}
.bar {
  flex: none;
  width: 56px;
}
.percent {
  flex: none;
  width: 36px;
  text-align: right;
}
.reason {
  margin: 0 0 4px 28px;
}
</style>
