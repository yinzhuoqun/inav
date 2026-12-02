<template>
  <router-view />
</template>

<script setup>
import { onMounted } from 'vue'
import api from '@/api'

onMounted(async () => {
  try {
    const { data } = await api.get('/public/settings')
    const accent = data?.settings?.theme_color
    if (accent) {
      document.documentElement.style.setProperty('--accent', accent)
      const meta = document.querySelector('meta[name="theme-color"]')
      if (meta) meta.setAttribute('content', accent)
    }
  } catch {
    /* theming is non-critical */
  }
})
</script>
