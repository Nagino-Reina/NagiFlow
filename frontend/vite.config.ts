import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'
import vuetify from 'vite-plugin-vuetify'
import vueI18n from '@intlify/unplugin-vue-i18n/vite'

const backendPort = process.env.NAGIFLOW_PORT ?? '8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueDevTools(),
    vuetify(),
    vueI18n({
      include: fileURLToPath(new URL('./src/locales/**', import.meta.url)),
      // Vuetify's own messages arrive as plain strings with placeholders, which
      // only the build with the message compiler can format.
      runtimeOnly: false,
    }),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    proxy: {
      '/api': {
        target: `http://127.0.0.1:${backendPort}`,
        configure: (proxy) => {
          // When the backend goes away during the event stream, the proxy
          // would leave the browser's side open, and the page would never
          // learn that the connection is lost.
          proxy.on('error', (_error, _request, response) => response.destroy())
        },
      },
    },
  },
  build: {
    outDir: fileURLToPath(new URL('../src/nagiflow/interface', import.meta.url)),
    emptyOutDir: true,
  },
})
