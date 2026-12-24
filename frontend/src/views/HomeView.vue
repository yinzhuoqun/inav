<template>
  <div
    id="top"
    class="home"
    :class="{ dark: isDark, 'sidebar-collapsed': sidebarCollapsed }"
  >
    <div class="bg-ornament ornament-a" />
    <div class="bg-ornament ornament-b" />

    <div v-if="loading" class="boot-screen">
      <span class="boot-logo"><i class="fa-solid fa-bookmark" /></span>
      <p>正在打开你的书签…</p>
      <span class="boot-bar"><i /></span>
    </div>

    <div v-else-if="error" class="boot-screen error-screen">
      <span class="boot-logo error"><i class="fa-solid fa-plug-circle-xmark" /></span>
      <h2>无法连接到 iNav 服务</h2>
      <p>{{ error }}</p>
      <el-button type="primary" round @click="load">重新加载</el-button>
    </div>

    <template v-else>
      <SidebarNav
        :class="{ open: mobileOpen }"
        :categories="categories"
        :settings="settings"
        :stats="stats"
        :authenticated="siteData.authenticated"
        :user="siteData.user"
        :active-id="activeId"
        :collapsed="sidebarCollapsed"
        @select="selectCategory"
        @login="goAdminLogin"
        @admin="goAdmin"
        @close="mobileOpen = false"
        @toggle-collapse="toggleSidebarCollapse"
      />
      <div v-if="mobileOpen" class="sidebar-mask" @click="mobileOpen = false" />

      <div class="home-main">
        <header class="mobile-bar">
          <button class="mobile-menu" type="button" aria-label="打开菜单" @click="mobileOpen = true">
            <i class="fa-solid fa-bars-staggered" />
          </button>
          <a class="mobile-brand" href="/">
            <span class="mobile-mark"><i class="fa-solid fa-bookmark" /></span>
            {{ settings.logo_text || settings.site_name || 'iNav' }}
          </a>
          <button class="mobile-user" type="button" :aria-label="isAdmin ? '管理后台' : '登录'" @click="isAdmin ? goAdmin() : goAdminLogin()">
            <i :class="isAdmin ? 'fa-solid fa-sliders' : 'fa-regular fa-user'" />
          </button>
        </header>

        <div class="topbar">
          <SearchPanel
            ref="searchPanelRef"
            v-model="query"
            class="search-area"
            :engine-name="engineName"
            :engine-key="engineKey"
            :header-style="headerStyle"
            :home-title="settings.home_title"
            :is-dark="isDark"
            @search="runSearch"
            @toggle-theme="toggleTheme"
          />
          <div class="side-area">
            <ClockCard />
            <WeatherCard
              :enabled="settings.weather_enabled"
              :city="settings.weather_city"
              :lat="settings.weather_lat"
              :lon="settings.weather_lon"
              :stats="stats"
            />
          </div>
        </div>

        <div v-if="settings.announcement" class="announcement">
          <i class="fa-solid fa-bullhorn" />
          <span>{{ settings.announcement }}</span>
        </div>

        <div v-if="query.trim()" class="search-summary">
          <span>
            <i class="fa-solid fa-magnifying-glass" />
            找到 <strong>{{ resultCount }}</strong> 个与「{{ query.trim() }}」相关的书签
          </span>
          <button type="button" @click="clearSearch">
            清空筛选 <i class="fa-solid fa-xmark" />
          </button>
        </div>

        <main class="content">
          <CategorySection
            v-for="category in displayCategories"
            :key="category.id"
            :category="category"
            :editable="isAdmin"
            :sortable="isAdmin && !query.trim()"
            @open="openLink"
            @edit="openLinkMenu"
            @reorder="reorderLinks"
            @back-top="backTop"
          />

          <div v-if="!displayCategories.length" class="empty-state">
            <span class="empty-icon">
              <i :class="query.trim() ? 'fa-solid fa-magnifying-glass' : 'fa-regular fa-folder-open'" />
            </span>
            <h2 v-if="query.trim()">没有找到匹配的书签</h2>
            <h2 v-else>还没有添加任何书签</h2>
            <p v-if="query.trim()">换个关键词试试，或者让 {{ engineName }} 帮你找找看。</p>
            <p v-else>登录管理后台，创建分类并添加你的第一个书签。</p>
            <div class="empty-actions">
              <el-button v-if="query.trim()" type="primary" round @click="runSearch">
                使用 {{ engineName }} 搜索
              </el-button>
              <el-button v-else type="primary" round @click="goAdminLogin">进入管理后台</el-button>
            </div>
          </div>
        </main>

        <footer class="footer">
          <div class="footer-main">
            <span class="footer-brand">
              <i class="fa-solid fa-bookmark" />
              {{ settings.site_name || 'iNav' }}
            </span>
            <span>{{ settings.footer_text || 'Powered by iNav · FastAPI + Vue' }}</span>
            <span v-if="settings.show_stats === 'true'" class="footer-stat">
              {{ stats.links ?? 0 }} 个书签 · {{ stats.categories ?? 0 }} 个分类
            </span>
          </div>
          <div class="footer-sub">
            <span>© {{ year }} {{ settings.site_name || 'iNav' }}</span>
            <a v-if="settings.icp" href="https://beian.miit.gov.cn/" target="_blank" rel="noopener noreferrer">
              {{ settings.icp }}
            </a>
            <a class="footer-login" href="/admin/login">管理登录</a>
          </div>
        </footer>
      </div>

      <button
        v-if="showBackTop"
        class="back-top"
        type="button"
        aria-label="回到顶部"
        @click="backTop"
      >
        <i class="fa-solid fa-arrow-up" />
      </button>

      <div
        v-if="linkMenu.visible"
        class="link-menu"
        role="menu"
        :style="{ left: `${linkMenu.x}px`, top: `${linkMenu.y}px` }"
        @click.stop
        @contextmenu.prevent
      >
        <button type="button" class="link-menu-item" role="menuitem" @click="editLinkFromMenu">
          <i class="fa-solid fa-pen" />
          <span>编辑</span>
        </button>
      </div>

      <LinkFormDrawer
        v-if="isAdmin"
        v-model="editDrawerVisible"
        :link="editingLink"
        :categories="categoryOptions"
        @saved="reloadSite"
      />
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import SidebarNav from '@/components/SidebarNav.vue'
import SearchPanel from '@/components/SearchPanel.vue'
import ClockCard from '@/components/ClockCard.vue'
import WeatherCard from '@/components/WeatherCard.vue'
import CategorySection from '@/components/CategorySection.vue'
import LinkFormDrawer from '@/components/LinkFormDrawer.vue'
import { ElMessage } from 'element-plus'
import { publicApi, linkApi, errorMessage } from '@/api'

const router = useRouter()
const loading = ref(true)
const error = ref('')
const siteData = ref({
  settings: {},
  categories: [],
  stats: {},
  user: null,
  authenticated: false,
  search_engines: {},
  current_search_engine: 'baidu',
})
const query = ref('')
const mobileOpen = ref(false)
let storedCollapsed = '0'
try {
  storedCollapsed = localStorage.getItem('inav_home_sidebar_collapsed') || '0'
} catch {
  storedCollapsed = '0'
}
const sidebarCollapsed = ref(storedCollapsed === '1')
const activeId = ref(null)
const showBackTop = ref(false)
const searchPanelRef = ref(null)
const year = new Date().getFullYear()

let scrollTicking = false

function getInitialDark() {
  try {
    const saved = localStorage.getItem('inav_public_theme')
    if (saved === 'dark') return true
    if (saved === 'light') return false
  } catch {
    /* ignore unavailable storage */
  }
  return Boolean(window.matchMedia?.('(prefers-color-scheme: dark)').matches)
}

const isDark = ref(getInitialDark())

function applyPublicDark(value) {
  document.documentElement.classList.toggle('public-dark', value)
}

function toggleTheme() {
  isDark.value = !isDark.value
  applyPublicDark(isDark.value)
  try {
    localStorage.setItem('inav_public_theme', isDark.value ? 'dark' : 'light')
  } catch {
    /* ignore unavailable storage */
  }
}

applyPublicDark(isDark.value)

const settings = computed(() => siteData.value.settings || {})
const stats = computed(() => siteData.value.stats || {})
const categories = computed(() => siteData.value.categories || [])
const engineKey = computed(() => siteData.value.current_search_engine || 'baidu')
const engineName = computed(
  () => siteData.value.search_engines?.[engineKey.value]?.name || '百度'
)
const headerStyle = computed(() => settings.value.header_style || 'midnight')
const isAdmin = computed(() => siteData.value.user?.role === 'admin')

function filterLinks(links, keyword) {
  return (links || []).filter((link) =>
    [link.title, link.url, link.description]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()
      .includes(keyword)
  )
}

function filterCategory(category, keyword, forceInclude = false) {
  const categoryText = `${category.name} ${category.description || ''}`.toLowerCase()
  const categoryMatch = forceInclude || categoryText.includes(keyword)
  const links = categoryMatch ? category.links || [] : filterLinks(category.links, keyword)
  const children = (category.children || [])
    .map((child) => filterCategory(child, keyword, categoryMatch))
    .filter(Boolean)
  if (!categoryMatch && !links.length && !children.length) return null
  const childCount = children.reduce((sum, child) => sum + (child.link_count || 0), 0)
  return {
    ...category,
    links,
    children,
    link_count: links.length + childCount,
    _categoryMatch: categoryMatch,
  }
}

const displayCategories = computed(() => {
  const keyword = query.value.trim().toLowerCase()
  if (!keyword) return categories.value
  return categories.value
    .map((category) => filterCategory(category, keyword))
    .filter(Boolean)
})

function countLinks(category) {
  return (
    (category.links?.length || 0) +
    (category.children || []).reduce((sum, child) => sum + countLinks(child), 0)
  )
}

const resultCount = computed(() =>
  displayCategories.value.reduce((sum, category) => sum + countLinks(category), 0)
)

function applyTheme() {
  const accent = settings.value.theme_color || '#1E9FFF'
  document.documentElement.style.setProperty('--accent', accent)
  const name = settings.value.site_name || 'iNav'
  const subtitle = settings.value.site_subtitle || '书签管理'
  document.title = `${name} - ${subtitle}`
  const meta = document.querySelector('meta[name="description"]')
  if (meta && settings.value.site_description) meta.setAttribute('content', settings.value.site_description)
}

async function fetchSite(silent) {
  if (!silent) loading.value = true
  error.value = ''
  try {
    const { data } = await publicApi.site()
    siteData.value = data
    applyTheme()
    if (!activeId.value && data.categories?.length) {
      activeId.value = data.categories[0].id
    }
    await nextTick()
    updateActiveSection()
    if (!silent) trackVisit()
  } catch (err) {
    if (!silent) error.value = errorMessage(err)
  } finally {
    if (!silent) loading.value = false
  }
}

function load() {
  return fetchSite(false)
}

function reloadSite() {
  return fetchSite(true)
}

function trackVisit() {
  publicApi
    .visit('/')
    .then(({ data }) => {
      if (data?.recorded && siteData.value.stats) {
        siteData.value.stats.visits_today = (siteData.value.stats.visits_today || 0) + 1
      }
    })
    .catch(() => {})
}

let statsRefreshing = false
let lastStatsRefresh = 0
let pendingClicks = 0

async function refreshStats() {
  if (pendingClicks > 0) return
  const now = Date.now()
  if (statsRefreshing || now - lastStatsRefresh < 1200) return
  statsRefreshing = true
  lastStatsRefresh = now
  try {
    const { data } = await publicApi.stats()
    if (data?.stats) {
      siteData.value.stats = { ...siteData.value.stats, ...data.stats }
    }
  } catch {
    /* stats refresh is non-critical */
  } finally {
    statsRefreshing = false
  }
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') refreshStats()
}

function trackClick(link) {
  const previousClicks = Number(link.clicks) || 0
  pendingClicks += 1
  link.clicks = previousClicks + 1
  if (siteData.value.stats) {
    siteData.value.stats.clicks = (Number(siteData.value.stats.clicks) || 0) + 1
  }

  publicApi
    .trackClick(link.id)
    .then(({ data }) => {
      if (data && typeof data.clicks === 'number') {
        link.clicks = Math.max(link.clicks, data.clicks)
      }
    })
    .catch(() => {
      link.clicks = previousClicks
      if (siteData.value.stats) {
        siteData.value.stats.clicks = Math.max(0, (Number(siteData.value.stats.clicks) || 0) - 1)
      }
    })
    .finally(() => {
      pendingClicks = Math.max(0, pendingClicks - 1)
    })
}

function openLink(link) {
  trackClick(link)
}

const linkMenu = reactive({ visible: false, x: 0, y: 0, link: null })
const editDrawerVisible = ref(false)
const editingLink = ref(null)

function flattenCategories(list, result = []) {
  for (const category of list || []) {
    result.push({ id: category.id, name: category.name, parent_id: category.parent_id ?? null })
    flattenCategories(category.children, result)
  }
  return result
}

const categoryOptions = computed(() => flattenCategories(categories.value))

function openLinkMenu(link, event) {
  if (!isAdmin.value) return
  linkMenu.visible = true
  linkMenu.x = Math.max(8, Math.min(event.clientX, window.innerWidth - 148))
  linkMenu.y = Math.max(8, Math.min(event.clientY, window.innerHeight - 52))
  linkMenu.link = link
}

function closeLinkMenu() {
  linkMenu.visible = false
  linkMenu.link = null
}

function editLinkFromMenu() {
  const link = linkMenu.link
  closeLinkMenu()
  if (!link) return
  editingLink.value = link
  editDrawerVisible.value = true
}

async function reorderLinks({ categoryId, linkIds }) {
  try {
    await linkApi.reorder({ category_id: categoryId, ids: linkIds })
    await reloadSite()
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存顺序失败'))
  }
}

function runSearch() {
  const keyword = query.value.trim()
  if (!keyword) {
    searchPanelRef.value?.focus()
    return
  }
  const engine = siteData.value.search_engines?.[engineKey.value]
  const template = engine?.url || 'https://www.baidu.com/s?wd={q}'
  const url = template.replace('{q}', encodeURIComponent(keyword))
  window.open(url, '_blank', 'noopener,noreferrer')
}

function clearSearch() {
  query.value = ''
}

function selectCategory(id) {
  mobileOpen.value = false
  if (query.value) query.value = ''
  activeId.value = id
  nextTick(() => {
    const element = document.getElementById(`category-${id}`)
    element?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
}

function goAdmin() {
  router.push('/admin')
}

function goAdminLogin() {
  router.push('/admin/login')
}

function toggleSidebarCollapse() {
  sidebarCollapsed.value = !sidebarCollapsed.value
  try {
    localStorage.setItem(
      'inav_home_sidebar_collapsed',
      sidebarCollapsed.value ? '1' : '0'
    )
  } catch {
    /* localStorage can be unavailable in private mode */
  }
}

function backTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function updateActiveSection() {
  const sections = Array.from(document.querySelectorAll('[id^="category-"]'))
  if (!sections.length) return
  let current = sections[0]
  for (const section of sections) {
    const top = section.getBoundingClientRect().top
    if (top <= 150) current = section
    else break
  }
  const id = Number(current.id.replace('category-', ''))
  if (!Number.isNaN(id)) activeId.value = id
}

function onScroll() {
  if (linkMenu.visible) closeLinkMenu()
  showBackTop.value = window.scrollY > 480
  if (scrollTicking) return
  scrollTicking = true
  window.requestAnimationFrame(() => {
    updateActiveSection()
    scrollTicking = false
  })
}

function onKeydown(event) {
  const tag = event.target?.tagName?.toLowerCase()
  const editing = tag === 'input' || tag === 'textarea' || event.target?.isContentEditable
  if (event.key === '/' && !editing) {
    event.preventDefault()
    searchPanelRef.value?.focus()
  }
  if (event.key === 'Escape') {
    if (linkMenu.visible) closeLinkMenu()
    else if (mobileOpen.value) mobileOpen.value = false
    else if (query.value) query.value = ''
  }
}

watch(mobileOpen, (open) => {
  document.body.style.overflow = open ? 'hidden' : ''
})

watch(displayCategories, (categories) => {
  if (!query.value.trim() || !categories.length) return
  const ids = new Set()
  const collect = (category) => {
    ids.add(category.id)
    ;(category.children || []).forEach(collect)
  }
  categories.forEach(collect)
  if (!ids.has(activeId.value)) activeId.value = categories[0].id
})

onMounted(() => {
  load()
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('click', closeLinkMenu)
  window.addEventListener('resize', closeLinkMenu)
  window.addEventListener('focus', refreshStats)
  window.addEventListener('pageshow', refreshStats)
  document.addEventListener('visibilitychange', handleVisibilityChange)
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('click', closeLinkMenu)
  window.removeEventListener('resize', closeLinkMenu)
  window.removeEventListener('focus', refreshStats)
  window.removeEventListener('pageshow', refreshStats)
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  document.body.style.overflow = ''
  document.documentElement.classList.remove('public-dark')
})
</script>

<style scoped>
.home {
  position: relative;
  min-height: 100vh;
  background: #eef2f7;
  overflow-x: hidden;
}
.home::before {
  content: '';
  position: fixed;
  inset: 0;
  z-index: 0;
  background: radial-gradient(900px 480px at 12% -8%, rgba(56, 189, 248, 0.13), transparent 60%),
    radial-gradient(760px 420px at 96% 4%, rgba(99, 102, 241, 0.1), transparent 62%),
    linear-gradient(180deg, #f2f6fb 0%, #eef2f7 42%, #edf1f7 100%);
  pointer-events: none;
}
.bg-ornament {
  position: fixed;
  border-radius: 50%;
  pointer-events: none;
  z-index: 0;
  filter: blur(2px);
}
.ornament-a {
  width: 420px;
  height: 420px;
  right: -160px;
  top: 34%;
  background: radial-gradient(circle, rgba(14, 165, 233, 0.07), transparent 68%);
}
.ornament-b {
  width: 520px;
  height: 520px;
  left: 160px;
  bottom: -300px;
  background: radial-gradient(circle, rgba(16, 185, 129, 0.06), transparent 70%);
}
.home-main {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  margin-left: 258px;
  padding: 24px 28px 28px;
  max-width: 1720px;
  transition: margin-left 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}
.topbar {
  display: flex;
  align-items: stretch;
  gap: 15px;
  margin-bottom: 20px;
}
.search-area {
  flex: 1 1 auto;
}
.side-area {
  display: flex;
  gap: 15px;
  flex: none;
}
.content {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 240px;
  flex: 1 0 auto;
}
.announcement {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 10px 16px;
  margin-bottom: 16px;
  border-radius: 12px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  font-size: 12.5px;
}
.announcement i {
  color: #f59e0b;
}
.search-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  padding: 9px 15px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid #e6ebf2;
  border-radius: 12px;
  font-size: 12.5px;
  color: #64748b;
}
.search-summary strong {
  color: var(--accent);
}
.search-summary button {
  border: 0;
  background: transparent;
  color: var(--accent);
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
}
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 64px 20px;
  background: rgba(255, 255, 255, 0.8);
  border: 1px dashed #dbe4ef;
  border-radius: 20px;
  text-align: center;
}
.empty-icon {
  width: 64px;
  height: 64px;
  border-radius: 20px;
  display: grid;
  place-items: center;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 26px;
  margin-bottom: 14px;
}
.empty-state h2 {
  margin: 0;
  font-size: 19px;
}
.empty-state p {
  margin: 7px 0 0;
  color: #94a3b8;
  font-size: 13px;
}
.empty-actions {
  margin-top: 18px;
}
.footer {
  margin-top: 30px;
  padding: 22px 4px 8px;
  border-top: 1px solid rgba(203, 213, 225, 0.5);
  color: #94a3b8;
  font-size: 11.5px;
}
.footer-main,
.footer-sub {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.footer-main {
  justify-content: space-between;
  padding-bottom: 7px;
}
.footer-brand {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #64748b;
  font-weight: 700;
  font-size: 12.5px;
}
.footer-brand i {
  color: var(--accent);
}
.footer-stat {
  color: #b0bccb;
}
.footer-sub {
  justify-content: flex-start;
  color: #b0bccb;
}
.footer-sub a:hover {
  color: var(--accent);
}
.footer-login {
  margin-left: auto;
  color: #b0bccb;
}
.back-top {
  position: fixed;
  right: 28px;
  bottom: 28px;
  z-index: 30;
  width: 42px;
  height: 42px;
  border: 1px solid #e2e8f0;
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.92);
  color: #64748b;
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.1);
  cursor: pointer;
  backdrop-filter: blur(8px);
  transition: all 0.2s ease;
}
.back-top:hover {
  color: #fff;
  background: var(--accent);
  border-color: var(--accent);
  transform: translateY(-2px);
}
.link-menu {
  position: fixed;
  z-index: 60;
  min-width: 132px;
  padding: 5px;
  border-radius: 11px;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid #e2e8f0;
  box-shadow: 0 14px 34px rgba(15, 23, 42, 0.16);
  backdrop-filter: blur(10px);
}
.link-menu-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: #334155;
  font-size: 12.5px;
  cursor: pointer;
  text-align: left;
}
.link-menu-item i {
  font-size: 11px;
  color: var(--accent);
}
.link-menu-item:hover {
  background: var(--accent-soft);
  color: var(--accent);
}
.home.dark .link-menu {
  background: rgba(17, 28, 46, 0.97);
  border-color: #243044;
  box-shadow: 0 14px 34px rgba(0, 0, 0, 0.42);
}
.home.dark .link-menu-item {
  color: #cbd5e1;
}
.home.dark .link-menu-item:hover {
  background: var(--accent-soft);
  color: var(--accent);
}
.boot-screen {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #64748b;
  position: relative;
  z-index: 2;
}
.boot-logo {
  width: 56px;
  height: 56px;
  border-radius: 18px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  color: #fff;
  font-size: 24px;
  box-shadow: 0 16px 36px color-mix(in srgb, var(--accent) 30%, transparent);
  animation: float 2.4s ease-in-out infinite;
}
.boot-logo.error {
  background: linear-gradient(135deg, #fb7185, #e11d48);
}
.boot-screen p {
  margin: 4px 0 0;
  font-size: 12.5px;
}
.boot-bar {
  width: 130px;
  height: 3px;
  border-radius: 99px;
  background: #e2e8f0;
  overflow: hidden;
}
.boot-bar i {
  display: block;
  width: 40%;
  height: 100%;
  border-radius: 99px;
  background: var(--accent);
  animation: loading 1.1s ease-in-out infinite;
}
.error-screen h2 {
  margin: 6px 0 0;
  font-size: 18px;
  color: #334155;
}
.error-screen p {
  color: #94a3b8;
  margin: 0 0 14px;
}
.mobile-bar {
  display: none;
}
.sidebar-mask {
  position: fixed;
  inset: 0;
  z-index: 35;
  background: rgba(15, 23, 42, 0.35);
  backdrop-filter: blur(2px);
}
@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-6px);
  }
}
@keyframes loading {
  0% {
    transform: translateX(-120%);
  }
  100% {
    transform: translateX(330%);
  }
}
@media (max-width: 1320px) {
  .side-area :deep(.clock-card),
  .side-area :deep(.weather-card) {
    width: 200px;
  }
}
@media (max-width: 1180px) {
  .topbar {
    flex-wrap: wrap;
  }
  .search-area {
    flex: 1 1 100%;
  }
  .side-area {
    flex: 1 1 100%;
  }
  .side-area :deep(.clock-card),
  .side-area :deep(.weather-card) {
    width: auto;
    flex: 1;
    min-height: 168px;
  }
}
@media (min-width: 961px) {
  .home.sidebar-collapsed .home-main {
    margin-left: 76px;
  }
}
@media (max-width: 960px) {
  .home-main {
    margin-left: 0;
    padding: 14px 18px 24px;
  }
  .mobile-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 54px;
    padding: 0 12px;
    margin-bottom: 12px;
    position: sticky;
    top: 0;
    z-index: 25;
    background: rgba(255, 255, 255, 0.86);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(226, 232, 240, 0.9);
    border-radius: 16px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
  }
  .mobile-menu,
  .mobile-user {
    width: 36px;
    height: 36px;
    border: 1px solid #e2e8f0;
    border-radius: 11px;
    background: #fff;
    color: #475467;
    cursor: pointer;
  }
  .mobile-brand {
    flex: 1;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 17px;
    font-weight: 800;
    letter-spacing: -0.3px;
    color: #0f172a;
  }
  .mobile-mark {
    width: 27px;
    height: 27px;
    border-radius: 8px;
    display: grid;
    place-items: center;
    background: linear-gradient(135deg, #38bdf8, var(--accent));
    color: #fff;
    font-size: 12px;
  }
  .side-area :deep(.clock-card),
  .side-area :deep(.weather-card) {
    min-height: 160px;
  }
}
@media (max-width: 640px) {
  .home-main {
    padding: 12px 14px 22px;
  }
  .side-area {
    flex-direction: row;
    gap: 10px;
  }
  .side-area :deep(.clock-card),
  .side-area :deep(.weather-card) {
    width: auto;
    min-width: 0;
    flex: 1 1 0;
    min-height: 0;
  }
  .footer-main {
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
  }
  .footer-login {
    margin-left: 0;
  }
  .back-top {
    right: 16px;
    bottom: 16px;
  }
  .search-summary {
    align-items: flex-start;
    flex-direction: column;
    gap: 6px;
  }
}
@media (max-width: 360px) {
  .side-area {
    flex-direction: column;
  }
}
</style>
