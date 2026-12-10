<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQuery } from '@pinia/colada'

import { listLicences, type Licence } from '@/api'
import { errorMessage } from '@/data/errors'

import LicenceDialog from './LicenceDialog.vue'

/** The licence of the assets shown, chosen from those recorded; the last item
 * records a new one. */
const props = defineProps<{
  value: string | null
  several: boolean
  save: (licenceId: string | null) => Promise<unknown>
}>()

const UNKNOWN = 'unknown'
const NEW = 'new'

interface Choice {
  value: string
  title: string
  licence?: Licence
}

const i18n = useI18n()
const { t } = i18n

const licences = useQuery({
  key: ['licences'],
  query: async () => (await listLicences()).data.items,
})

const items = computed<Choice[]>(() => [
  { value: UNKNOWN, title: t('licences.unknown') },
  ...(licences.data.value ?? []).map((licence) => ({
    value: licence.id,
    title: licence.spdx_id ?? licence.name ?? licence.id,
    licence,
  })),
  { value: NEW, title: t('licences.newEllipsis') },
])

const error = ref('')
const dialogOpen = ref(false)
const edited = ref<Licence | null>(null)

async function set(licenceId: string | null) {
  try {
    await props.save(licenceId)
    error.value = ''
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
}

function choose(value: string | null) {
  if (value === NEW) {
    edited.value = null
    dialogOpen.value = true
  } else if (value !== null) {
    void set(value === UNKNOWN ? null : value)
  }
}

function edit(licence: Licence) {
  edited.value = licence
  dialogOpen.value = true
}

function onSaved(licence: Licence) {
  if (edited.value === null) void set(licence.id)
}
</script>

<template>
  <v-select
    :model-value="several ? null : (value ?? UNKNOWN)"
    :items="items"
    :label="t('members.licence_id')"
    :placeholder="several ? t('detail.severalValues') : undefined"
    :persistent-placeholder="several"
    :error-messages="error"
    hide-details="auto"
    @update:model-value="choose"
  >
    <template #item="{ props: itemProps, item }">
      <v-divider v-if="item.value === NEW" />
      <v-list-item v-bind="itemProps">
        <template v-if="item.licence?.entered_by === 'creator'" #append>
          <v-btn
            class="text-none"
            size="small"
            variant="text"
            :aria-label="t('licences.editFor', { name: item.title })"
            @click.stop="edit(item.licence)"
          >
            {{ t('licences.editEllipsis') }}
          </v-btn>
        </template>
      </v-list-item>
    </template>
  </v-select>
  <LicenceDialog v-model="dialogOpen" :licence="edited" @saved="onSaved" />
</template>
