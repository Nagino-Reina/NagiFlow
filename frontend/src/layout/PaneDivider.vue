<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { mdiChevronDown, mdiChevronLeft, mdiChevronRight, mdiChevronUp } from '@mdi/js'

import { actionOfKey, afterAction, afterDrag, type Orientation, type PanelState } from './sizes'

const props = defineProps<{
  orientation: Orientation
  /** The panel is to the right of the divider or below it. */
  panelAfter?: boolean
  min: number
  max: number
  /** The name of the panel the divider resizes. */
  label: string
  /** The id of that panel's element. */
  controls: string
}>()
const panel = defineModel<PanelState>({ required: true })

const { t } = useI18n()
const limits = computed(() => ({ min: props.min, max: props.max }))

function onPointerDown(event: PointerEvent) {
  if ((event.target as HTMLElement).closest('button')) return
  const divider = event.currentTarget as HTMLElement
  divider.setPointerCapture(event.pointerId)
  const vertical = props.orientation === 'vertical'
  const startAt = vertical ? event.clientX : event.clientY
  const start = { ...panel.value }

  const onMove = (move: PointerEvent) => {
    const moved = (vertical ? move.clientX : move.clientY) - startAt
    panel.value = afterDrag(start, props.panelAfter ? -moved : moved, limits.value)
  }
  const onEnd = () => {
    divider.removeEventListener('pointermove', onMove)
    divider.removeEventListener('pointerup', onEnd)
    divider.removeEventListener('pointercancel', onEnd)
  }
  divider.addEventListener('pointermove', onMove)
  divider.addEventListener('pointerup', onEnd)
  divider.addEventListener('pointercancel', onEnd)
}

function onKeydown(event: KeyboardEvent) {
  const action = actionOfKey(event.key, props.orientation, props.panelAfter)
  if (action === null) return
  event.preventDefault()
  panel.value = afterAction(panel.value, action, limits.value)
}

function toggle() {
  panel.value = afterAction(panel.value, 'toggle', limits.value)
}

const toggleLabel = computed(() =>
  t(panel.value.collapsed ? 'divider.open' : 'divider.collapse', { panel: props.label }),
)

const icon = computed(() => {
  const pointsAtPanel = !panel.value.collapsed
  if (props.orientation === 'vertical') {
    return props.panelAfter === pointsAtPanel ? mdiChevronRight : mdiChevronLeft
  }
  return props.panelAfter === pointsAtPanel ? mdiChevronDown : mdiChevronUp
})
</script>

<template>
  <div
    class="divider"
    :class="[orientation, { after: panelAfter }]"
    role="separator"
    tabindex="0"
    :aria-orientation="orientation"
    :aria-label="label"
    :aria-controls="controls"
    :aria-valuenow="panel.collapsed ? 0 : panel.size"
    :aria-valuemin="0"
    :aria-valuemax="max"
    @pointerdown="onPointerDown"
    @keydown="onKeydown"
  >
    <button
      class="toggle"
      type="button"
      tabindex="-1"
      :title="toggleLabel"
      :aria-label="toggleLabel"
      @click="toggle"
    >
      <v-icon :icon="icon" size="14" />
    </button>
  </div>
</template>

<style scoped>
.divider {
  flex: none;
  position: relative;
  background: rgba(var(--v-border-color), var(--v-border-opacity));
  touch-action: none;
  z-index: 3;
}
.divider.vertical {
  width: 5px;
  cursor: col-resize;
}
.divider.horizontal {
  height: 5px;
  cursor: row-resize;
}
.divider:hover,
.divider:focus-visible {
  background: rgb(var(--v-theme-primary));
  outline: none;
}
.toggle {
  position: absolute;
  display: grid;
  place-items: center;
  background: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  border: 1px solid rgba(var(--v-border-color), 0.4);
  border-radius: 4px;
  cursor: pointer;
  padding: 0;
}
/* The toggle reaches from its divider towards the work area, so that it is
   whole when its panel is collapsed and the divider lies at the window's edge. */
.vertical .toggle {
  top: 50%;
  left: 0;
  width: 17px;
  height: 36px;
  transform: translateY(-50%);
}
.vertical.after .toggle {
  left: auto;
  right: 0;
}
.horizontal .toggle {
  left: 50%;
  bottom: 0;
  height: 17px;
  width: 36px;
  transform: translateX(-50%);
}
</style>
