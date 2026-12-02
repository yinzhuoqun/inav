<template>
  <aside class="sidebar" :class="{ collapsed }">
    <div class="brand">
      <a class="brand-mark" href="/" aria-label="iNav 首页">
        <i class="fa-solid fa-bookmark" />
      </a>
      <div class="brand-text">
        <strong>{{ settings.logo_text || settings.site_name || 'iNav' }}</strong>
        <span>{{ settings.site_subtitle || '书签管理' }}</span>
      </div>
      <button
        class="collapse-btn"
        type="button"
        :aria-label="collapsed ? '展开侧边栏' : '收起侧边栏'"
        :title="collapsed ? '展开侧边栏' : '收起侧边栏'"
        @click="$emit('toggle-collapse')"
      >
        <i :class="collapsed ? 'fa-solid fa-angles-right' : 'fa-solid fa-angles-left'" />
      </button>
      <button class="close-btn" type="button" aria-label="关闭菜单" @click="$emit('close')">
        <i class="fa-solid fa-xmark" />
      </button>
    </div>

    <div class="nav-scroll">
      <p class="nav-label">我的分类</p>
      <nav class="nav-list">
        <div v-for="category in categories" :key="category.id" class="nav-group">
          <button
            type="button"
            class="nav-item"
            :class="{ active: isCategoryActive(category) }"
            :title="`${category.name} · ${category.link_count} 个书签`"
            @click="$emit('select', category.id)"
          >
            <CategoryIcon :icon="category.icon" :size="32" />
            <span class="nav-name">{{ category.name }}</span>
            <span class="nav-count">{{ category.link_count }}</span>
            <span
              v-if="category.children?.length"
              class="nav-chevron"
              :class="{ open: expanded[category.id] }"
              role="button"
              tabindex="0"
              aria-label="展开子分类"
              @click.stop="toggle(category.id)"
              @keydown.enter.stop="toggle(category.id)"
            >
              <i class="fa-solid fa-chevron-right" />
            </span>
          </button>

          <transition name="sub">
            <div v-if="category.children?.length && expanded[category.id]" class="sub-list">
              <button
                v-for="child in category.children"
                :key="child.id"
                type="button"
                class="sub-item"
                :class="{ active: activeId === child.id }"
                @click="$emit('select', child.id)"
              >
                <span class="sub-dot" />
                <span class="sub-name">{{ child.name }}</span>
                <span class="sub-count">{{ child.link_count }}</span>
              </button>
            </div>
          </transition>
        </div>

        <div v-if="!categories.length" class="nav-empty">
          <i class="fa-regular fa-folder-open" />
          <span>还没有分类</span>
        </div>
      </nav>
    </div>

    <div class="sidebar-foot">
      <div v-if="settings.show_stats === 'true'" class="mini-stats">
        <div class="mini-stat">
          <strong>{{ stats.links ?? 0 }}</strong>
          <span>书签</span>
        </div>
        <span class="mini-divider" />
        <div class="mini-stat">
          <strong>{{ stats.clicks ?? 0 }}</strong>
          <span>点击</span>
        </div>
        <span class="mini-divider" />
        <div class="mini-stat">
          <strong>{{ stats.visits_today ?? 0 }}</strong>
          <span>今日访问</span>
        </div>
      </div>

      <div
        v-if="authenticated"
        class="user-card"
        :title="collapsed ? (user?.role === 'admin' ? '进入管理后台' : '已登录') : ''"
        @click="onUserClick"
      >
        <span class="avatar">{{ (user?.nickname || user?.username || 'A').slice(0, 1) }}</span>
        <div class="user-meta">
          <strong>{{ user?.nickname || user?.username }}</strong>
          <span>{{ user?.role === 'admin' ? '管理员' : '用户' }} · 已登录</span>
        </div>
        <button
          v-if="user?.role === 'admin'"
          class="user-action"
          type="button"
          title="进入管理后台"
          @click.stop="$emit('admin')"
        >
          <i class="fa-solid fa-sliders" />
        </button>
        <span v-else class="user-action static" title="普通用户">
          <i class="fa-regular fa-circle-user" />
        </span>
      </div>
      <div v-else class="user-card guest" title="登录管理书签" @click="$emit('login')">
        <span class="avatar guest-avatar"><i class="fa-regular fa-user" /></span>
        <div class="user-meta">
          <strong>尚未登录</strong>
          <span>登录管理你的书签</span>
        </div>
        <i class="fa-solid fa-arrow-right enter-icon" />
      </div>
    </div>
  </aside>
</template>

<script setup>
import { reactive, watch } from 'vue'
import CategoryIcon from './CategoryIcon.vue'

const props = defineProps({
  categories: { type: Array, default: () => [] },
  settings: { type: Object, default: () => ({}) },
  stats: { type: Object, default: () => ({}) },
  authenticated: { type: Boolean, default: false },
  user: { type: Object, default: null },
  activeId: { type: [Number, String], default: null },
  collapsed: { type: Boolean, default: false },
})

const emit = defineEmits(['select', 'login', 'admin', 'close', 'toggle-collapse'])

const expanded = reactive({})

function toggle(id) {
  expanded[id] = !expanded[id]
}

function isCategoryActive(category) {
  return (
    props.activeId === category.id ||
    (category.children || []).some((child) => child.id === props.activeId)
  )
}

function onUserClick() {
  if (!props.authenticated) {
    emit('login')
  } else if (props.user?.role === 'admin') {
    emit('admin')
  }
}

watch(
  () => props.activeId,
  (activeId) => {
    for (const category of props.categories) {
      if (
        category.id === activeId ||
        category.children?.some((child) => child.id === activeId)
      ) {
        expanded[category.id] = true
      }
    }
  },
  { immediate: true }
)
</script>

<style scoped>
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  z-index: 40;
  width: 258px;
  display: flex;
  flex-direction: column;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(250, 252, 255, 0.96));
  border-right: 1px solid rgba(226, 232, 240, 0.9);
  backdrop-filter: blur(18px);
  box-shadow: 8px 0 30px rgba(15, 23, 42, 0.035);
  transition: width 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}

.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 24px 22px 20px;
}
.brand-mark {
  width: 40px;
  height: 40px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 18px;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  box-shadow: 0 8px 20px color-mix(in srgb, var(--accent) 35%, transparent);
  flex: none;
}
.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
  line-height: 1.15;
}
.brand-text strong {
  font-size: 20px;
  letter-spacing: -0.4px;
  font-weight: 800;
  color: #0f172a;
}
.brand-text span {
  margin-top: 3px;
  font-size: 10.5px;
  letter-spacing: 2.4px;
  text-transform: uppercase;
  color: #9aa8ba;
}
.collapse-btn {
  width: 26px;
  height: 26px;
  flex: none;
  display: grid;
  place-items: center;
  border: 1px solid #e6ebf2;
  border-radius: 8px;
  background: #fff;
  color: #94a3b8;
  font-size: 9px;
  cursor: pointer;
  transition: color 0.16s ease, background 0.16s ease, border-color 0.16s ease;
}
.collapse-btn:hover {
  color: var(--accent);
  border-color: color-mix(in srgb, var(--accent) 30%, #fff);
  background: var(--accent-soft);
}
.close-btn {
  display: none;
  margin-left: auto;
  width: 32px;
  height: 32px;
  border: 0;
  border-radius: 9px;
  background: #f1f5f9;
  color: #64748b;
  cursor: pointer;
}

.nav-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 4px 14px 14px;
  scrollbar-width: thin;
}
.nav-label {
  margin: 8px 10px 10px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 2px;
  color: #a5b2c2;
  text-transform: uppercase;
}
.nav-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.nav-group {
  display: flex;
  flex-direction: column;
}
.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 7px 9px;
  border: 0;
  border-radius: 12px;
  background: transparent;
  color: #475467;
  cursor: pointer;
  text-align: left;
  transition: background 0.18s ease, color 0.18s ease, transform 0.18s ease;
}
.nav-item:hover {
  background: #f2f6fc;
}
.nav-item.active {
  background: linear-gradient(
    135deg,
    color-mix(in srgb, var(--accent) 92%, #fff),
    var(--accent)
  );
  color: #fff;
  box-shadow: 0 8px 20px color-mix(in srgb, var(--accent) 26%, transparent);
}
.nav-item.active :deep(.category-icon) {
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
}
.nav-name {
  flex: 1;
  min-width: 0;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.nav-count {
  font-size: 10.5px;
  color: #a4b1c2;
  background: #f1f5f9;
  border-radius: 99px;
  padding: 1px 7px;
  min-width: 22px;
  text-align: center;
}
.nav-item.active .nav-count {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}
.nav-chevron {
  display: grid;
  place-items: center;
  width: 18px;
  height: 18px;
  font-size: 9px;
  border-radius: 6px;
  color: #9aa8ba;
  transition: transform 0.2s ease;
}
.nav-chevron.open {
  transform: rotate(90deg);
}
.nav-item.active .nav-chevron {
  color: rgba(255, 255, 255, 0.85);
}
.sub-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin: 3px 0 4px 21px;
  padding-left: 12px;
  border-left: 1px dashed #dbe4ef;
}
.sub-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  border: 0;
  background: transparent;
  padding: 6px 8px;
  border-radius: 8px;
  color: #7b8a9e;
  cursor: pointer;
  font-size: 12px;
  text-align: left;
}
.sub-item:hover {
  background: #f2f6fc;
  color: var(--accent);
}
.sub-item.active {
  color: var(--accent);
  font-weight: 600;
  background: color-mix(in srgb, var(--accent) 8%, #fff);
}
.sub-dot {
  width: 4px;
  height: 4px;
  border-radius: 99px;
  background: currentColor;
  opacity: 0.55;
}
.sub-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sub-count {
  font-size: 10px;
  opacity: 0.65;
}
.nav-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 26px 0;
  color: #b8c3d1;
  font-size: 12px;
}
.nav-empty i {
  font-size: 22px;
}

.sidebar-foot {
  padding: 12px 16px 18px;
  border-top: 1px solid rgba(226, 232, 240, 0.8);
  background: rgba(255, 255, 255, 0.7);
}
.mini-stats {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #f7f9fc;
  border: 1px solid #eef2f7;
  border-radius: 12px;
  padding: 9px 12px;
  margin-bottom: 10px;
}
.mini-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  flex: 1;
}
.mini-stat strong {
  font-size: 13px;
  font-weight: 700;
  color: #334155;
  font-variant-numeric: tabular-nums;
}
.mini-stat span {
  font-size: 9.5px;
  color: #9aa8ba;
}
.mini-divider {
  width: 1px;
  height: 20px;
  background: #e6ebf2;
}
.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 12px;
  cursor: pointer;
  transition: background 0.18s ease;
}
.user-card:hover {
  background: #f2f6fc;
}
.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  color: #fff;
  font-size: 13px;
  font-weight: 700;
  flex: none;
}
.guest-avatar {
  background: #eef2f7;
  color: #94a3b8;
}
.user-meta {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}
.user-meta strong {
  font-size: 12.5px;
  color: #334155;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-meta span {
  font-size: 10px;
  color: #9aa8ba;
}
.user-action {
  width: 28px;
  height: 28px;
  border: 0;
  border-radius: 8px;
  background: #f1f5f9;
  color: #64748b;
  cursor: pointer;
}
.user-action.static {
  display: grid;
  place-items: center;
  cursor: default;
  background: transparent;
}
.user-action:hover {
  background: var(--accent);
  color: #fff;
}
.enter-icon {
  font-size: 11px;
  color: #b6c2d1;
}

.sub-enter-active,
.sub-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.sub-enter-from,
.sub-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@media (min-width: 961px) {
  .sidebar.collapsed {
    width: 76px;
  }
  .sidebar.collapsed .brand {
    flex-direction: column;
    gap: 8px;
    padding: 18px 0 14px;
  }
  .sidebar.collapsed .brand-text {
    display: none;
  }
  .sidebar.collapsed .collapse-btn {
    margin: 0;
  }
  .sidebar.collapsed .nav-scroll {
    padding: 2px 8px 12px;
  }
  .sidebar.collapsed .nav-label {
    display: none;
  }
  .sidebar.collapsed .nav-item {
    justify-content: center;
    gap: 0;
    padding: 8px 0;
  }
  .sidebar.collapsed .nav-name,
  .sidebar.collapsed .nav-count,
  .sidebar.collapsed .nav-chevron,
  .sidebar.collapsed .sub-list {
    display: none;
  }
  .sidebar.collapsed .nav-empty span {
    display: none;
  }
  .sidebar.collapsed .sidebar-foot {
    padding: 10px 8px;
  }
  .sidebar.collapsed .mini-stats {
    display: none;
  }
  .sidebar.collapsed .user-card {
    flex-direction: column;
    gap: 5px;
    justify-content: center;
    padding: 8px 0;
  }
  .sidebar.collapsed .user-meta,
  .sidebar.collapsed .user-action,
  .sidebar.collapsed .enter-icon {
    display: none;
  }
  .sidebar.collapsed .avatar {
    width: 34px;
    height: 34px;
  }
}

@media (max-width: 960px) {
  .sidebar {
    transform: translateX(-100%);
    transition: transform 0.26s cubic-bezier(0.22, 1, 0.36, 1);
    box-shadow: 24px 0 60px rgba(15, 23, 42, 0.18);
  }
  .sidebar.open {
    transform: translateX(0);
  }
  .collapse-btn {
    display: none;
  }
  .close-btn {
    display: grid;
    place-items: center;
  }
}
</style>
