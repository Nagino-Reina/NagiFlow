<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { mdiAlert, mdiDotsHorizontal, mdiLock } from '@mdi/js'

import type { Asset } from '@/api'

import { KIND_ICONS } from './kinds'

defineProps<{ asset: Asset; highlighted: boolean }>()
const emit = defineEmits<{
  pick: [keys: { ctrl: boolean; shift: boolean }]
  /** Asks for the menu of the row, at an element or at a point. */
  menu: [at: HTMLElement | [number, number]]
}>()

const { t } = useI18n()

function onKeydown(event: KeyboardEvent) {
  const row = event.currentTarget as HTMLElement
  if (event.key === 'ContextMenu' || (event.key === 'F10' && event.shiftKey)) {
    event.preventDefault()
    emit('menu', row)
  } else if (event.key === 'Enter' || event.key === ' ') {
    if (event.target !== row) return
    event.preventDefault()
    emit('pick', { ctrl: event.ctrlKey || event.metaKey, shift: event.shiftKey })
  } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    const next = event.key === 'ArrowDown' ? 'nextElementSibling' : 'previousElementSibling'
    const neighbour = row.parentElement?.[next]?.querySelector<HTMLElement>('.asset-row')
    if (!neighbour) return
    event.preventDefault()
    neighbour.focus()
  }
}
</script>

<template>
  <div
    class="asset-row"
    :class="{ highlighted }"
    role="option"
    tabindex="0"
    :aria-selected="highlighted"
    @click="emit('pick', { ctrl: $event.ctrlKey || $event.metaKey, shift: $event.shiftKey })"
    @contextmenu.prevent="emit('menu', [$event.clientX, $event.clientY])"
    @keydown="onKeydown"
  >
    <v-icon :icon="KIND_ICONS[asset.kind]" size="small" :aria-label="t(`kinds.${asset.kind}`)" />
    <span class="name text-truncate">{{ asset.name }}</span>
    <v-icon
      v-if="asset.missing"
      :icon="mdiAlert"
      size="small"
      color="warning"
      :title="t('assets.missing')"
      :aria-label="t('assets.missing')"
    />
    <v-icon
      v-if="asset.protected"
      :icon="mdiLock"
      size="x-small"
      :title="t('assets.protected')"
      :aria-label="t('assets.protected')"
    />
    <v-btn
      class="more"
      :icon="mdiDotsHorizontal"
      size="x-small"
      variant="text"
      :aria-label="t('common.moreFor', { name: asset.name })"
      @click.stop="emit('menu', $event.currentTarget as HTMLElement)"
    />
  </div>
</template>

<style scoped>
.asset-row {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  padding: 0 4px 0 12px;
  cursor: default;
  user-select: none;
}
.asset-row:hover {
  background: rgba(var(--v-theme-on-surface), var(--v-hover-opacity));
}
.asset-row.highlighted {
  background: rgba(var(--v-theme-primary), var(--v-activated-opacity));
}
.asset-row:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary));
  outline-offset: -2px;
}
.name {
  flex: 1 1 0;
  min-width: 0;
}
.more {
  visibility: hidden;
}
.asset-row:hover .more,
.asset-row:focus-within .more {
  visibility: visible;
}
</style>
