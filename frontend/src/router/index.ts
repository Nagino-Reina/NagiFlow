import { ref } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'

import WorkScreen from '@/layout/WorkScreen.vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** The screen uses the whole window between the main menu and the status bar. */
    fullPage?: boolean
  }
}

/** Where a full page leads back to. */
export const lastWorkAddress = ref('/')

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: WorkScreen },
    {
      path: '/settings/:section',
      name: 'settings',
      component: () => import('@/pages/SettingsPage.vue'),
      meta: { fullPage: true },
    },
    {
      path: '/:unknown(.*)*',
      name: 'not-found',
      component: () => import('@/pages/NotFoundPage.vue'),
      meta: { fullPage: true },
    },
  ],
})

router.afterEach((to) => {
  if (!to.meta.fullPage) lastWorkAddress.value = to.fullPath
})

export default router
