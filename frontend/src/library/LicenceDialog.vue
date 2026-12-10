<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { createLicence, updateLicence, type Licence, type NewLicence } from '@/api'
import { errorMessage } from '@/data/errors'
import { useRefresh } from '@/data/refresh'

import { SPDX_SUGGESTIONS } from './spdx'

/** Records a licence, or changes one the creator entered. */
const props = defineProps<{
  /** The licence to change; none for a new one. */
  licence: Licence | null
}>()
const open = defineModel<boolean>({ required: true })
const emit = defineEmits<{ saved: [licence: Licence] }>()

const i18n = useI18n()
const { t } = i18n
const refresh = useRefresh()

const COMMERCIAL_USES = ['unknown', 'allowed', 'forbidden', 'conditional'] as const
const ATTRIBUTIONS = ['unknown', 'required', 'not_required'] as const

const form = reactive({
  spdx_id: '',
  name: '',
  text_location: '',
  commercial_use: 'unknown' as Licence['commercial_use'],
  attribution: 'unknown' as Licence['attribution'],
  other_conditions: '',
})
const busy = ref(false)
const error = ref('')

watch(open, (isOpen) => {
  if (!isOpen) return
  form.spdx_id = props.licence?.spdx_id ?? ''
  form.name = props.licence?.name ?? ''
  form.text_location = props.licence?.text_location ?? ''
  form.commercial_use = props.licence?.commercial_use ?? 'unknown'
  form.attribution = props.licence?.attribution ?? 'unknown'
  form.other_conditions = props.licence?.other_conditions ?? ''
  error.value = ''
})

const identified = computed(() => form.spdx_id.trim() !== '' || form.name.trim() !== '')

async function save() {
  if (!identified.value) return
  const body: NewLicence = {
    spdx_id: form.spdx_id.trim() || null,
    name: form.name.trim() || null,
    text_location: form.text_location.trim() || null,
    commercial_use: form.commercial_use,
    attribution: form.attribution,
    other_conditions: form.other_conditions.trim() || null,
  }
  busy.value = true
  try {
    const saved = props.licence
      ? (await updateLicence({ path: { id: props.licence.id }, body })).data
      : (await createLicence({ body })).data
    refresh('licences', 'assets', 'actions')
    emit('saved', saved)
    open.value = false
  } catch (failure) {
    error.value = errorMessage(failure, i18n)
  }
  busy.value = false
}
</script>

<template>
  <v-dialog v-model="open" max-width="520">
    <v-card :title="licence ? t('licences.edit') : t('licences.new')">
      <v-form @submit.prevent="save">
        <v-card-text class="d-flex flex-column ga-3">
          <v-combobox
            :model-value="form.spdx_id"
            :items="SPDX_SUGGESTIONS"
            :label="t('licences.spdxId')"
            :hint="t('licences.spdxHint')"
            persistent-hint
            autofocus
            @update:model-value="form.spdx_id = $event ?? ''"
          />
          <v-text-field
            v-model="form.name"
            :label="t('licences.name')"
            :hint="t('licences.nameHint')"
            persistent-hint
          />
          <v-text-field
            v-model="form.text_location"
            :label="t('licences.textLocation')"
            hide-details
          />
          <v-select
            v-model="form.commercial_use"
            :items="
              COMMERCIAL_USES.map((value) => ({ value, title: t(`licences.commercial.${value}`) }))
            "
            :label="t('licences.commercialUse')"
            hide-details
          />
          <v-select
            v-model="form.attribution"
            :items="
              ATTRIBUTIONS.map((value) => ({ value, title: t(`licences.attributions.${value}`) }))
            "
            :label="t('licences.attribution')"
            hide-details
          />
          <v-textarea
            v-model="form.other_conditions"
            :label="t('licences.otherConditions')"
            rows="2"
            auto-grow
            hide-details
          />
          <v-alert v-if="error" type="error" variant="tonal">{{ error }}</v-alert>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn class="text-none" @click="open = false">{{ t('common.cancel') }}</v-btn>
          <v-btn
            class="text-none"
            color="primary"
            variant="flat"
            type="submit"
            :disabled="!identified || busy"
          >
            {{ licence ? t('common.save') : t('common.create') }}
          </v-btn>
        </v-card-actions>
      </v-form>
    </v-card>
  </v-dialog>
</template>
