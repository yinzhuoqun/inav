<template>
  <div class="admin-shell" :class="{ collapsed, 'mobile-open': mobileOpen }">
    <div v-if="mobileOpen" class="mobile-mask" @click="mobileOpen = false" />

    <aside class="admin-aside">
      <div class="aside-brand">
        <a class="aside-logo" href="/admin">
          <i class="fa-solid fa-bookmark" />
        </a>
        <div v-if="!collapsed" class="aside-brand-text">
          <strong>iNav</strong>
          <span>管理后台</span>
        </div>
        <button
          v-if="!collapsed"
          class="aside-collapse"
          type="button"
          title="收起菜单"
          @click="toggleCollapse"
        >
          <i class="fa-solid fa-angles-left" />
        </button>
      </div>

      <div class="aside-scroll">
        <p v-if="!collapsed" class="menu-label">工作台</p>
        <nav class="aside-nav">
          <router-link
            v-for="item in primaryMenu"
            :key="item.path"
            :to="item.path"
            class="nav-link"
            :class="{ active: isActive(item) }"
            @click="mobileOpen = false"
          >
            <span class="nav-icon"><i :class="item.icon" /></span>
            <span v-if="!collapsed" class="nav-text">{{ item.label }}</span>
          </router-link>
        </nav>

        <p v-if="!collapsed" class="menu-label">内容管理</p>
        <nav v-else class="menu-divider" />
        <nav class="aside-nav">
          <router-link
            v-for="item in contentMenu"
            :key="item.path"
            :to="item.path"
            class="nav-link"
            :class="{ active: isActive(item) }"
            @click="mobileOpen = false"
          >
            <span class="nav-icon"><i :class="item.icon" /></span>
            <span v-if="!collapsed" class="nav-text">{{ item.label }}</span>
          </router-link>
        </nav>

        <p v-if="!collapsed" class="menu-label">系统</p>
        <nav v-else class="menu-divider" />
        <nav class="aside-nav">
          <router-link
            v-for="item in systemMenu"
            :key="item.path"
            :to="item.path"
            class="nav-link"
            :class="{ active: isActive(item) }"
            @click="mobileOpen = false"
          >
            <span class="nav-icon"><i :class="item.icon" /></span>
            <span v-if="!collapsed" class="nav-text">{{ item.label }}</span>
          </router-link>
        </nav>
      </div>

      <div class="aside-foot">
        <router-link to="/admin/account" class="aside-user" @click="mobileOpen = false">
          <span class="aside-avatar">{{ (auth.user?.nickname || auth.user?.username || 'A').slice(0, 1) }}</span>
          <span v-if="!collapsed" class="aside-user-info">
            <strong>{{ auth.user?.nickname || auth.user?.username || '管理员' }}</strong>
            <em>{{ auth.user?.role === 'admin' ? '超级管理员' : '普通用户' }}</em>
          </span>
        </router-link>
        <button v-if="!collapsed" class="logout-btn" type="button" title="退出登录" @click="logout">
          <i class="fa-solid fa-arrow-right-from-bracket" />
        </button>
      </div>
    </aside>

    <div class="admin-main">
      <header class="admin-topbar">
        <div class="topbar-left">
          <button class="mobile-toggle" type="button" aria-label="打开菜单" @click="mobileOpen = true">
            <i class="fa-solid fa-bars-staggered" />
          </button>
          <button
            v-if="collapsed"
            class="collapse-open"
            type="button"
            title="展开菜单"
            @click="toggleCollapse"
          >
            <i class="fa-solid fa-angles-right" />
          </button>
          <div class="breadcrumb">
            <span class="crumb-root">控制台</span>
            <i class="fa-solid fa-chevron-right crumb-sep" />
            <span class="crumb-current">{{ route.meta.title || '概览' }}</span>
          </div>
        </div>

        <div class="topbar-right">
          <a class="topbar-btn ghost" href="/" target="_blank" rel="noopener">
            <i class="fa-solid fa-arrow-up-right-from-square" />
            <span>查看前台</span>
          </a>
          <router-link class="topbar-btn ghost icon-only" to="/admin/transfer" title="导入 / 导出">
            <i class="fa-solid fa-file-import" />
          </router-link>
          <el-dropdown trigger="click" @command="handleCommand">
            <button class="user-trigger" type="button">
              <span class="user-avatar">{{ (auth.user?.nickname || auth.user?.username || 'A').slice(0, 1) }}</span>
              <span class="user-name">{{ auth.user?.nickname || auth.user?.username }}</span>
              <i class="fa-solid fa-chevron-down user-caret" />
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="account">
                  <i class="fa-regular fa-user" /> 个人中心
                </el-dropdown-item>
                <el-dropdown-item command="settings">
                  <i class="fa-solid fa-sliders" /> 站点设置
                </el-dropdown-item>
                <el-dropdown-item command="home" divided>
                  <i class="fa-solid fa-house" /> 返回前台
                </el-dropdown-item>
                <el-dropdown-item command="logout">
                  <i class="fa-solid fa-arrow-right-from-bracket" /> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <div class="admin-content">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const collapsed = ref(localStorage.getItem('inav_sidebar_collapsed') === '1')
const mobileOpen = ref(false)

const primaryMenu = [{ path: '/admin', label: '概览', icon: 'fa-solid fa-chart-pie' }]

const contentMenu = [
  {
    path: '/admin/categories',
    label: '分类管理',
    icon: 'fa-solid fa-layer-group',
  },
  {
    path: '/admin/links',
    label: '链接管理',
    icon: 'fa-solid fa-link',
  },
  {
    path: '/admin/transfer',
    label: '导入与导出',
    icon: 'fa-solid fa-file-import',
  },
  {
    path: '/admin/quick-add',
    label: '快速添加',
    icon: 'fa-solid fa-bolt',
  },
]

const systemMenu = [
  { path: '/admin/users', label: '用户管理', icon: 'fa-solid fa-users' },
  { path: '/admin/settings', label: '站点设置', icon: 'fa-solid fa-sliders' },
  { path: '/admin/account', label: '个人中心', icon: 'fa-regular fa-circle-user' },
]

function isActive(item) {
  if (item.path === '/admin') return route.path === '/admin'
  return route.path.startsWith(item.path)
}

function toggleCollapse() {
  collapsed.value = !collapsed.value
  localStorage.setItem('inav_sidebar_collapsed', collapsed.value ? '1' : '0')
}

async function logout() {
  await auth.logout()
  ElMessage.success('已退出登录')
  router.replace('/admin/login')
}

function handleCommand(command) {
  if (command === 'logout') logout()
  else if (command === 'home') window.open('/', '_blank', 'noopener')
  else if (command === 'account') router.push('/admin/account')
  else if (command === 'settings') router.push('/admin/settings')
}
</script>

<style scoped>
.admin-shell {
  min-height: 100vh;
  background: #f4f6fa;
  --aside-width: 238px;
}
.admin-shell.collapsed {
  --aside-width: 76px;
}
.admin-aside {
  position: fixed;
  inset: 0 auto 0 0;
  z-index: 50;
  width: var(--aside-width);
  display: flex;
  flex-direction: column;
  color: #cbd5e1;
  background: linear-gradient(180deg, #0b1220 0%, #0f172a 55%, #111c2f 100%);
  border-right: 1px solid rgba(148, 163, 184, 0.1);
  transition: width 0.22s ease, transform 0.24s ease;
  overflow: hidden;
}
.aside-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 68px;
  padding: 0 18px;
  flex: none;
}
.aside-logo {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  flex: none;
  color: #fff;
  font-size: 17px;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  box-shadow: 0 8px 22px rgba(30, 159, 255, 0.3);
}
.aside-brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
  min-width: 0;
}
.aside-brand-text strong {
  color: #f8fafc;
  font-size: 18px;
  letter-spacing: -0.3px;
  font-weight: 800;
}
.aside-brand-text span {
  margin-top: 2px;
  font-size: 9.5px;
  letter-spacing: 2px;
  color: #64748b;
}
.aside-collapse {
  margin-left: auto;
  width: 25px;
  height: 25px;
  border: 1px solid rgba(148, 163, 184, 0.16);
  border-radius: 7px;
  background: transparent;
  color: #64748b;
  font-size: 9px;
  cursor: pointer;
}
.aside-collapse:hover {
  color: #e2e8f0;
  background: rgba(148, 163, 184, 0.1);
}
.aside-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 6px 12px 18px;
  scrollbar-width: thin;
}
.aside-scroll::-webkit-scrollbar {
  width: 3px;
}
.aside-scroll::-webkit-scrollbar-thumb {
  background: rgba(148, 163, 184, 0.2);
}
.menu-label {
  margin: 14px 12px 7px;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: #475569;
  white-space: nowrap;
}
.menu-divider {
  height: 1px;
  margin: 10px 12px;
  background: rgba(148, 163, 184, 0.1);
}
.aside-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: 11px;
  height: 41px;
  padding: 0 12px;
  border-radius: 10px;
  color: #94a3b8;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.16s ease;
  white-space: nowrap;
}
.nav-link:hover {
  color: #e2e8f0;
  background: rgba(148, 163, 184, 0.08);
}
.nav-link.active {
  color: #fff;
  background: linear-gradient(
    100deg,
    color-mix(in srgb, var(--accent) 26%, transparent),
    rgba(30, 159, 255, 0.08)
  );
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 24%, transparent);
}
.nav-link.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 10px;
  bottom: 10px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: #38bdf8;
}
.nav-icon {
  width: 20px;
  display: grid;
  place-items: center;
  font-size: 14px;
  flex: none;
}
.nav-link.active .nav-icon {
  color: #38bdf8;
}
.nav-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}
.aside-foot {
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  border-top: 1px solid rgba(148, 163, 184, 0.1);
}
.aside-user {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
  padding: 5px;
  border-radius: 9px;
}
.aside-user:hover {
  background: rgba(148, 163, 184, 0.08);
}
.aside-avatar {
  width: 31px;
  height: 31px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  flex: none;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
}
.aside-user-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.3;
}
.aside-user-info strong {
  font-size: 12px;
  color: #e2e8f0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.aside-user-info em {
  font-style: normal;
  font-size: 9.5px;
  color: #64748b;
}
.logout-btn {
  width: 28px;
  height: 28px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #64748b;
  cursor: pointer;
}
.logout-btn:hover {
  color: #f87171;
  background: rgba(248, 113, 113, 0.1);
}

.admin-main {
  margin-left: var(--aside-width);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  transition: margin-left 0.22s ease;
}
.admin-topbar {
  position: sticky;
  top: 0;
  z-index: 30;
  height: 64px;
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 0 26px;
  background: rgba(255, 255, 255, 0.86);
  border-bottom: 1px solid #e8edf4;
  backdrop-filter: blur(16px);
}
.topbar-left,
.topbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.breadcrumb {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  min-width: 0;
}
.crumb-root {
  color: #94a3b8;
}
.crumb-sep {
  font-size: 8px;
  color: #cbd5e1;
}
.crumb-current {
  color: #1e293b;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.topbar-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 12px;
  border-radius: 9px;
  border: 1px solid #e6ebf2;
  background: #fff;
  color: #64748b;
  font-size: 12px;
  transition: all 0.16s ease;
}
.topbar-btn:hover {
  color: var(--accent);
  border-color: color-mix(in srgb, var(--accent) 35%, #fff);
  background: var(--accent-soft);
}
.topbar-btn.icon-only {
  width: 34px;
  padding: 0;
  justify-content: center;
}
.user-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid #e6ebf2;
  background: #fff;
  border-radius: 99px;
  padding: 3px 10px 3px 3px;
  cursor: pointer;
  color: #334155;
}
.user-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
}
.user-name {
  font-size: 12px;
  font-weight: 600;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-caret {
  font-size: 8px;
  color: #94a3b8;
}
.collapse-open,
.mobile-toggle {
  width: 32px;
  height: 32px;
  border: 1px solid #e6ebf2;
  border-radius: 8px;
  background: #fff;
  color: #64748b;
  font-size: 11px;
  cursor: pointer;
}
.mobile-toggle {
  display: none;
}
.admin-content {
  flex: 1;
  min-width: 0;
  padding-bottom: 10px;
}
.page-enter-active,
.page-leave-active {
  transition: opacity 0.16s ease, transform 0.16s ease;
}
.page-enter-from {
  opacity: 0;
  transform: translateY(5px);
}
.page-leave-to {
  opacity: 0;
}
.mobile-mask {
  display: none;
}

.admin-shell.collapsed .aside-brand {
  justify-content: center;
  padding: 0;
}
.admin-shell.collapsed .nav-link {
  justify-content: center;
  padding: 0;
}
.admin-shell.collapsed .nav-icon {
  width: auto;
}
.admin-shell.collapsed .aside-user {
  justify-content: center;
  padding: 0;
}
.admin-shell.collapsed .aside-foot {
  justify-content: center;
  padding: 12px 8px;
}

@media (max-width: 900px) {
  .admin-aside {
    transform: translateX(-100%);
    width: 238px;
  }
  .admin-shell.mobile-open .admin-aside {
    transform: translateX(0);
  }
  .admin-main {
    margin-left: 0;
  }
  .mobile-toggle {
    display: grid;
    place-items: center;
  }
  .mobile-mask {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 45;
    background: rgba(15, 23, 42, 0.4);
  }
  .collapse-open,
  .aside-collapse {
    display: none;
  }
  .admin-topbar {
    padding: 0 16px;
  }
  .topbar-btn.ghost span {
    display: none;
  }
  .user-name {
    display: none;
  }
  .user-trigger {
    padding-right: 7px;
  }
}

@media (max-width: 620px) {
  .admin-topbar {
    padding: 0 10px;
    gap: 8px;
  }
  .breadcrumb .crumb-root,
  .breadcrumb .crumb-sep {
    display: none;
  }
  .topbar-right {
    gap: 6px;
  }
  .topbar-right .topbar-btn.ghost:not(.icon-only) {
    display: none;
  }
  .crumb-current {
    max-width: 120px;
  }
}
</style>
