import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { PiniaColada } from '@pinia/colada'

import App from './App.vue'
import { followEvents } from './data/cache'
import { i18n } from './plugins/i18n'
import { vuetify } from './plugins/vuetify'
import router from './router'
import './styles/main.css'

const pinia = createPinia()

createApp(App).use(pinia).use(PiniaColada).use(i18n).use(vuetify).use(router).mount('#app')

followEvents(pinia)
