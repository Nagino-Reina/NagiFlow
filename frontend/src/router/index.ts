import { ref } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'

import LowerPanel from '@/layout/LowerPanel.vue'
import WorkScreen from '@/layout/WorkScreen.vue'
import AssetPanel from '@/library/AssetPanel.vue'
import AssetWork from '@/library/AssetWork.vue'
import DetailPanel from '@/library/DetailPanel.vue'
import HomeWork from '@/projects/HomeWork.vue'
import ProjectWork from '@/projects/ProjectWork.vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** The screen uses the whole window between the main menu and the status bar. */
    fullPage?: boolean
  }
}

/** Where a full page leads back to. */
export const lastWorkAddress = ref('/')

/** The panels around the work area, the same on every screen of the layout. */
const panels = { assets: AssetPanel, detail: DetailPanel, lower: LowerPanel }

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: WorkScreen,
      children: [
        { path: '', name: 'home', components: { work: HomeWork, ...panels } },
        { path: 'projects/:id', name: 'project', components: { work: ProjectWork, ...panels } },
        { path: 'assets/:id?', name: 'assets', components: { work: AssetWork, ...panels } },
      ],
    },
    {
      path: '/removed',
      name: 'removed',
      component: () => import('@/pages/RemovedPage.vue'),
      meta: { fullPage: true },
    },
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
