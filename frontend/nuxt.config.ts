export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  devtools: { enabled: false },
  css: ['~/assets/css/main.css'],
  runtimeConfig: {
    gatewayUrl: process.env.GATEWAY_URL || 'http://127.0.0.1:8000'
  },
  nitro: { preset: 'node-server' },
  typescript: { strict: true }
})
