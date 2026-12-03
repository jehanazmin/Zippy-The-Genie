export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: false,
  devtools: { enabled: false },
  devServer: { port: 3010 },
  css: ['~/assets/css/main.css'],
  runtimeConfig: {
    backendUrl: 'http://127.0.0.1:8401',
  },
  app: {
    head: {
      title: 'Twenty Questions',
      htmlAttrs: { lang: 'en' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: 'Can you guess what the genie is thinking of in 20 questions?' },
        { name: 'theme-color', content: '#5b3df5' },
      ],
      link: [{ rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' }],
    },
  },
})
