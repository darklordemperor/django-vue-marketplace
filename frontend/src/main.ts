import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from '@/App.vue'
import '@/assets/main.css'
import { createAppRouter } from '@/core/router'
import { initThemeFromPreference } from '@/core/theme/useTheme'

initThemeFromPreference()

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(createAppRouter())
app.mount('#app')
