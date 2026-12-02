import { defineStore } from 'pinia'
import { authApi, TOKEN_KEY } from '@/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: null,
    ready: false,
    loading: false,
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    isAdmin: (state) => state.user?.role === 'admin',
    displayName: (state) => state.user?.nickname || state.user?.username || '',
  },
  actions: {
    setSession(token, user) {
      this.token = token
      this.user = user
      if (token) localStorage.setItem(TOKEN_KEY, token)
      else localStorage.removeItem(TOKEN_KEY)
    },
    clear() {
      this.token = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
    },
    async init(force = false) {
      if (this.ready && !force) return
      if (!this.token) {
        this.ready = true
        return
      }
      try {
        const { data } = await authApi.me()
        this.user = data
      } catch {
        this.clear()
      } finally {
        this.ready = true
      }
    },
    async login(credentials) {
      this.loading = true
      try {
        const { data } = await authApi.login(credentials)
        this.setSession(data.access_token, data.user)
        this.ready = true
        return data
      } finally {
        this.loading = false
      }
    },
    async logout() {
      try {
        await authApi.logout()
      } catch {
        /* ignore network errors on logout */
      }
      this.clear()
    },
  },
})
