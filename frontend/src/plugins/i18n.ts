import { createI18n } from 'vue-i18n'
import { zhHant as vuetifyZhHant } from 'vuetify/locale'

import zhHant from '@/locales/zh-Hant.json'

export const i18n = createI18n({
  legacy: false,
  locale: 'zh-Hant',
  fallbackLocale: 'zh-Hant',
  messages: {
    'zh-Hant': { ...zhHant, $vuetify: vuetifyZhHant },
  },
})
