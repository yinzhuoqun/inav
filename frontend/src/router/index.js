import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/HomeView.vue'),
  },
  {
    path: '/admin/login',
    name: 'admin-login',
    component: () => import('@/views/AdminLogin.vue'),
    meta: { title: '管理员登录' },
  },
  {
    path: '/login',
    redirect: '/admin/login',
  },
  {
    path: '/admin',
    component: () => import('@/views/admin/AdminLayout.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      {
        path: '',
        name: 'dashboard',
        component: () => import('@/views/admin/DashboardView.vue'),
        meta: { title: '概览' },
      },
      {
        path: 'categories',
        name: 'categories',
        component: () => import('@/views/admin/CategoriesView.vue'),
        meta: { title: '分类管理' },
      },
      {
        path: 'links',
        name: 'links',
        component: () => import('@/views/admin/LinksView.vue'),
        meta: { title: '链接管理' },
      },
      {
        path: 'users',
        name: 'users',
        component: () => import('@/views/admin/UsersView.vue'),
        meta: { title: '用户管理' },
      },
      {
        path: 'transfer',
        name: 'transfer',
        component: () => import('@/views/admin/TransferView.vue'),
        meta: { title: '导入与导出' },
      },
      {
        path: 'quick-add',
        name: 'quick-add',
        component: () => import('@/views/admin/QuickAddView.vue'),
        meta: { title: '快速添加' },
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('@/views/admin/SettingsView.vue'),
        meta: { title: '站点设置' },
      },
      {
        path: 'account',
        name: 'account',
        component: () => import('@/views/admin/AccountView.vue'),
        meta: { title: '个人中心' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFound.vue'),
    meta: { title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, top: 20, behavior: 'smooth' }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth) {
    await auth.init()
    if (!auth.isLoggedIn) {
      return {
        path: '/admin/login',
        query: { redirect: to.fullPath },
      }
    }
    if (to.meta.requiresAdmin && auth.user?.role !== 'admin') {
      return { path: '/', query: { forbidden: '1' } }
    }
  }
  if (to.name === 'admin-login') {
    await auth.init()
    if (auth.isLoggedIn && auth.user?.role === 'admin') {
      return { path: String(to.query.redirect || '/admin') }
    }
  }
  return true
})

router.afterEach((to) => {
  const base = 'iNav'
  if (to.meta.title) document.title = `${to.meta.title} · ${base}`
  else if (to.name !== 'home') document.title = base
})

export default router
