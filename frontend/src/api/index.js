import axios from 'axios'

export const TOKEN_KEY = 'inav_token'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  withCredentials: true,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const url = error?.config?.url || ''
    if (status === 401 && !url.includes('/auth/login')) {
      localStorage.removeItem(TOKEN_KEY)
      if (window.location.pathname.startsWith('/admin') && !window.location.pathname.includes('/login')) {
        const redirect = encodeURIComponent(window.location.pathname + window.location.search)
        window.location.assign(`/admin/login?expired=1&redirect=${redirect}`)
      }
    }
    return Promise.reject(error)
  }
)

export function errorMessage(error, fallback = '操作失败，请稍后重试') {
  const detail = error?.response?.data?.detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || String(item)).join('；')
  }
  if (typeof detail === 'string' && detail) return detail
  if (error?.code === 'ECONNABORTED') return '请求超时，请检查网络或服务状态'
  return error?.message || fallback
}

export const publicApi = {
  site: () => api.get('/public/site'),
  stats: () => api.get('/public/stats'),
  visit: (path = '/') => api.post('/public/visit', null, { params: { path } }),
  trackClick: (id) =>
    api.post(`/public/links/${id}/click`, null, {
      headers: {
        Authorization: localStorage.getItem(TOKEN_KEY)
          ? `Bearer ${localStorage.getItem(TOKEN_KEY)}`
          : undefined,
      },
    }),
  health: () => api.get('/public/health'),
}

export const authApi = {
  login: (payload) => api.post('/auth/login', payload),
  logout: () => api.post('/auth/logout'),
  me: () => api.get('/auth/me'),
  changePassword: (payload) => api.put('/auth/password', payload),
  updateProfile: (payload) => api.put('/auth/profile', payload),
}

export const categoryApi = {
  list: () => api.get('/admin/categories'),
  create: (payload) => api.post('/admin/categories', payload),
  update: (id, payload) => api.put(`/admin/categories/${id}`, payload),
  remove: (id) => api.delete(`/admin/categories/${id}`),
}

export const linkApi = {
  list: (params) => api.get('/admin/links', { params }),
  get: (id) => api.get(`/admin/links/${id}`),
  create: (payload) => api.post('/admin/links', payload),
  update: (id, payload) => api.put(`/admin/links/${id}`, payload),
  remove: (id) => api.delete(`/admin/links/${id}`),
  batch: (payload) => api.post('/admin/links/batch', payload),
  reorder: (payload) => api.post('/admin/links/reorder', payload),
  fetchMeta: (url) => api.post('/admin/links/fetch-meta', { url }),
}

export const userApi = {
  list: (params) => api.get('/admin/users', { params }),
  create: (payload) => api.post('/admin/users', payload),
  update: (id, payload) => api.put(`/admin/users/${id}`, payload),
  remove: (id) => api.delete(`/admin/users/${id}`),
}

export const settingApi = {
  get: () => api.get('/admin/settings'),
  update: (values) => api.put('/admin/settings', { values }),
}

export const statsApi = {
  overview: () => api.get('/admin/stats/overview'),
  systemInfo: () => api.get('/admin/system/info'),
  reset: () => api.post('/admin/stats/reset'),
}

export const transferApi = {
  importFile: (file, onProgress) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/admin/import', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress,
      timeout: 120000,
    })
  },
  exportFile: (format) =>
    api.get('/admin/export', {
      params: { format },
      responseType: 'blob',
      timeout: 120000,
    }),
}

export const quickAddApi = {
  token: () => api.get('/admin/quick-add/token'),
  rotateToken: () => api.post('/admin/quick-add/token/rotate'),
}

export const aiApi = {
  status: () => api.get('/admin/ai/status'),
  suggest: (payload) => api.post('/admin/ai/suggest', payload),
  suggestForLink: (payload) => api.post('/admin/ai/suggest-for-link', payload),
}

export default api
