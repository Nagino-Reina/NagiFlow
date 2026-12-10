<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { mdiMenuDown, mdiTrayArrowDown } from '@mdi/js'

import { useProjectId } from '@/projects/current'
import { useLibraryStore } from '@/stores/library'
import { useUploadsStore } from '@/stores/uploads'

import AssetList from './AssetList.vue'
import FilterChips from './FilterChips.vue'
import FilterMenu from './FilterMenu.vue'
import ModelImportDialog from './ModelImportDialog.vue'
import ScopeMenu from './ScopeMenu.vue'
import { placeOf } from './scope'
import UploadRow from './UploadRow.vue'

/** Finds an asset to look at or to use, and takes in the files dropped on it. */
const { t } = useI18n()
const library = useLibraryStore()
const uploads = useUploadsStore()
const projectId = useProjectId()

const place = computed(() => placeOf(library.choice, projectId.value))

const picker = ref<HTMLInputElement | null>(null)
const importingModel = ref(false)
const draggedOver = ref(0)

function take(files: FileList | null | undefined) {
  if (files && files.length > 0) uploads.add([...files], place.value)
}

function onPicked() {
  take(picker.value?.files)
  if (picker.value) picker.value.value = ''
}

function carriesFiles(event: DragEvent): boolean {
  return event.dataTransfer?.types.includes('Files') ?? false
}

function onDrop(event: DragEvent) {
  draggedOver.value = 0
  take(event.dataTransfer?.files)
}
</script>

<template>
  <div
    class="asset-panel"
    :class="{ receiving: draggedOver > 0 }"
    @dragenter="carriesFiles($event) && (draggedOver += 1)"
    @dragleave="carriesFiles($event) && (draggedOver = Math.max(0, draggedOver - 1))"
    @dragover="carriesFiles($event) && $event.preventDefault()"
    @drop.prevent="onDrop"
  >
    <div class="head">
      <ScopeMenu />
      <div class="d-flex align-center ga-1">
        <v-text-field
          v-model="library.search"
          :placeholder="t('assets.search')"
          :aria-label="t('assets.search')"
          type="search"
          clearable
          hide-details
        />
        <FilterMenu />
      </div>
      <FilterChips />
    </div>
    <v-divider />

    <div v-if="uploads.rows.length > 0" class="uploads" :aria-label="t('uploads.title')">
      <UploadRow
        v-for="row in uploads.rows"
        :key="row.key"
        :row="row"
        @give-up="uploads.giveUp(row.key)"
        @send-again="uploads.sendAgain(row.key)"
      />
    </div>
    <AssetList />

    <v-divider />
    <div class="foot">
      <input
        ref="picker"
        type="file"
        multiple
        hidden
        tabindex="-1"
        :aria-label="t('assets.import')"
        @change="onPicked"
      />
      <v-btn-group variant="tonal" divided class="import">
        <v-btn class="text-none main" :prepend-icon="mdiTrayArrowDown" @click="picker?.click()">
          {{ t('assets.import') }}
        </v-btn>
        <v-menu location="top end">
          <template #activator="{ props: activator }">
            <v-btn
              v-bind="activator"
              :icon="mdiMenuDown"
              :aria-label="t('assets.importOther')"
              :title="t('assets.importOther')"
            />
          </template>
          <v-list>
            <v-list-item :title="t('models.importEllipsis')" @click="importingModel = true" />
          </v-list>
        </v-menu>
      </v-btn-group>
    </div>

    <ModelImportDialog v-model="importingModel" :place="place" />
  </div>
</template>

<style scoped>
.asset-panel {
  flex: 1 1 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.asset-panel.receiving {
  outline: 2px dashed rgb(var(--v-theme-primary));
  outline-offset: -4px;
}
.head {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px;
}
.uploads {
  flex: none;
  max-height: 40%;
  overflow-y: auto;
}
.foot {
  padding: 8px;
}
.import {
  display: flex;
  width: 100%;
}
.main {
  flex: 1 1 0;
}
</style>
