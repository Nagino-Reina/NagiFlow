import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'

import { createProject } from '@/api'
import { useRefresh } from '@/data/refresh'
import { useDialogsStore } from '@/stores/dialogs'
import { useMessages } from '@/stores/messages'

/** Asks for the name of a new project, creates it and opens it. */
export function useNewProject() {
  const { t } = useI18n()
  const router = useRouter()
  const dialogs = useDialogsStore()
  const { fail } = useMessages()
  const refresh = useRefresh()

  return async () => {
    const name = await dialogs.askName({
      title: t('projects.new'),
      label: t('projects.name'),
      action: t('common.create'),
    })
    if (name === null) return
    try {
      const project = (await createProject({ body: { name } })).data
      refresh('projects')
      await router.push({ name: 'project', params: { id: project.id } })
    } catch (failure) {
      fail(failure)
    }
  }
}
