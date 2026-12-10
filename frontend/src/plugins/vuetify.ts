import 'vuetify/styles'
import { createVuetify, type ThemeDefinition } from 'vuetify'
import { aliases, mdi } from 'vuetify/iconsets/mdi-svg'
import { createVueI18nAdapter } from 'vuetify/locale/adapters/vue-i18n'
import { useI18n } from 'vue-i18n'

import { i18n } from './i18n'

const ACCENT = '#4c9bf5'

const dark: ThemeDefinition = {
  dark: true,
  colors: {
    background: '#161616',
    surface: '#202020',
    'surface-bright': '#343434',
    'surface-light': '#2b2b2b',
    'surface-variant': '#3a3a3a',
    'on-surface-variant': '#e0e0e0',
    primary: ACCENT,
    secondary: '#8a8f98',
    error: '#f2685f',
    warning: '#e6a23c',
    success: '#5bbf7a',
    info: ACCENT,
  },
  variables: {
    'border-color': '#ffffff',
    'border-opacity': 0.1,
    'high-emphasis-opacity': 0.9,
    'medium-emphasis-opacity': 0.62,
  },
}

const light: ThemeDefinition = {
  dark: false,
  colors: {
    background: '#e9e9eb',
    surface: '#f6f6f7',
    'surface-bright': '#ffffff',
    'surface-light': '#eeeeef',
    'surface-variant': '#d9d9dc',
    primary: '#1f6fd0',
    secondary: '#5f6670',
  },
  variables: {
    'border-color': '#000000',
    'border-opacity': 0.14,
  },
}

export const vuetify = createVuetify({
  icons: { defaultSet: 'mdi', aliases, sets: { mdi } },
  theme: { defaultTheme: 'dark', themes: { dark, light } },
  defaults: {
    global: { density: 'compact', ripple: false },
    VBtn: { rounded: 'sm', elevation: 0 },
    VCard: { rounded: 'sm', elevation: 0, border: true },
    VMenu: { VList: { border: true, elevation: 0, rounded: 'sm' } },
    VTextField: { variant: 'outlined', rounded: 'sm', hideDetails: 'auto' },
    VTextarea: { variant: 'outlined', rounded: 'sm', hideDetails: 'auto' },
    VSelect: { variant: 'outlined', rounded: 'sm', hideDetails: 'auto' },
    VCombobox: { variant: 'outlined', rounded: 'sm', hideDetails: 'auto' },
    VAutocomplete: { variant: 'outlined', rounded: 'sm', hideDetails: 'auto' },
    VChip: { rounded: 'sm', size: 'small' },
    VAppBar: { elevation: 0, density: "default", height: 36 },
    VTooltip: { openDelay: 400 },
  },
  locale: { adapter: createVueI18nAdapter({ i18n, useI18n }) },
})
