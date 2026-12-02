<template>
  <section class="search-panel" :class="`style-${headerStyle}`">
    <div class="glow glow-a" />
    <div class="glow glow-b" />
    <div class="grid-lines" />
    <button
      class="theme-toggle"
      type="button"
      :aria-label="isDark ? '切换到浅色模式' : '切换到深色模式'"
      :title="isDark ? '切换到浅色模式' : '切换到深色模式'"
      @click="$emit('toggle-theme')"
    >
      <i :class="isDark ? 'fa-solid fa-sun' : 'fa-solid fa-moon'" />
      <span>{{ isDark ? '浅色' : '深色' }}</span>
    </button>
    <div class="panel-content">
      <p class="eyebrow">
        <span class="dot" />
        MY BOOKMARKS
        <span class="eyebrow-line" />
      </p>
      <h1>{{ homeTitle || '我的书签，一处部署，随处访问' }}</h1>
      <div class="search-row">
        <div class="search-box" :class="{ focused }">
          <i class="fa-solid fa-magnifying-glass search-icon" />
          <input
            ref="inputRef"
            :value="modelValue"
            type="search"
            placeholder="搜索书签名称、网址或描述…"
            aria-label="搜索书签"
            autocomplete="off"
            spellcheck="false"
            @input="$emit('update:modelValue', $event.target.value)"
            @keydown.enter="$emit('search')"
            @focus="focused = true"
            @blur="focused = false"
          />
          <button
            v-if="modelValue"
            class="clear-btn"
            type="button"
            aria-label="清空搜索"
            @click="$emit('update:modelValue', ''); focus()"
          >
            <i class="fa-solid fa-xmark" />
          </button>
          <kbd v-else class="slash-hint">/</kbd>
        </div>
        <button class="engine-btn" type="button" :title="`使用${engineName}搜索`" @click="$emit('search')">
          <span class="engine-icon">{{ engineInitial }}</span>
          <span>{{ engineName }}一下</span>
          <i class="fa-solid fa-arrow-right" />
        </button>
      </div>
      <p class="search-tip">
        <template v-if="modelValue">
          正在站内筛选，按 Enter 使用 {{ engineName }} 搜索「{{ modelValue }}」
        </template>
        <template v-else>
          输入关键词实时筛选书签 · 按 <kbd>/</kbd> 快速聚焦 · Enter 联网搜索
        </template>
      </p>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  engineName: { type: String, default: '百度' },
  engineKey: { type: String, default: 'baidu' },
  headerStyle: { type: String, default: 'midnight' },
  homeTitle: { type: String, default: '' },
  isDark: { type: Boolean, default: false },
})

defineEmits(['update:modelValue', 'search', 'toggle-theme'])

const inputRef = ref(null)
const focused = ref(false)

const engineInitial = computed(() => {
  const map = { baidu: '百', bing: 'B', google: 'G', sogou: '搜', 360: '360' }
  return map[props.engineKey] || '搜'
})

function focus() {
  inputRef.value?.focus()
}

defineExpose({ focus })
</script>

<style scoped>
.search-panel {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  min-height: 196px;
  border-radius: 22px;
  overflow: hidden;
  color: #fff;
  background: linear-gradient(120deg, #0f172a 0%, #1e293b 58%, #334155 100%);
  box-shadow: 0 22px 50px rgba(15, 23, 42, 0.22);
  isolation: isolate;
}
.style-ocean {
  background: linear-gradient(120deg, #082f49 0%, #075985 55%, #0e7490 100%);
}
.style-forest {
  background: linear-gradient(120deg, #052e16 0%, #065f46 60%, #0f766e 100%);
}
.style-sunset {
  background: linear-gradient(120deg, #431407 0%, #9a3412 52%, #be123c 100%);
}
.style-plum {
  background: linear-gradient(120deg, #2e1065 0%, #5b21b6 55%, #7e22ce 100%);
}
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(0.5px);
  opacity: 0.5;
  pointer-events: none;
}
.glow-a {
  width: 300px;
  height: 300px;
  right: -80px;
  top: -140px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.55), transparent 68%);
}
.glow-b {
  width: 360px;
  height: 360px;
  right: 140px;
  bottom: -260px;
  background: radial-gradient(circle, color-mix(in srgb, var(--accent) 55%, transparent), transparent 70%);
}
.grid-lines {
  position: absolute;
  inset: 0;
  opacity: 0.16;
  background-image: linear-gradient(rgba(255, 255, 255, 0.28) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.28) 1px, transparent 1px);
  background-size: 46px 46px;
  mask-image: radial-gradient(circle at 72% 40%, #000 0%, transparent 68%);
  pointer-events: none;
}
.theme-toggle {
  position: absolute;
  top: 18px;
  right: 22px;
  z-index: 3;
  height: 31px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 11px;
  border-radius: 99px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.85);
  font-family: inherit;
  font-size: 10.5px;
  font-weight: 500;
  letter-spacing: 0.3px;
  cursor: pointer;
  backdrop-filter: blur(8px);
  transition: background 0.18s ease, border-color 0.18s ease, transform 0.18s ease;
}
.theme-toggle:hover {
  background: rgba(255, 255, 255, 0.18);
  border-color: rgba(255, 255, 255, 0.28);
  transform: translateY(-1px);
}
.theme-toggle i {
  font-size: 11px;
  color: #fde68a;
}
.panel-content {
  position: relative;
  z-index: 1;
  padding: 26px 30px 22px;
  display: flex;
  flex-direction: column;
  height: 100%;
  justify-content: center;
}
.eyebrow {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 9px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 2.6px;
  color: rgba(255, 255, 255, 0.6);
}
.dot {
  width: 6px;
  height: 6px;
  border-radius: 99px;
  background: #34d399;
  box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.16);
}
.eyebrow-line {
  width: 36px;
  height: 1px;
  background: rgba(255, 255, 255, 0.2);
}
h1 {
  margin: 0 0 18px;
  font-size: clamp(20px, 2vw, 27px);
  line-height: 1.3;
  font-weight: 700;
  letter-spacing: -0.5px;
  color: #fff;
  max-width: 620px;
  text-shadow: 0 4px 20px rgba(0, 0, 0, 0.18);
}
.search-row {
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 760px;
}
.search-box {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
  height: 48px;
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 10px 30px rgba(2, 6, 23, 0.24);
  padding: 0 14px;
  transition: box-shadow 0.2s ease, transform 0.2s ease;
}
.search-box.focused {
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 35%, transparent),
    0 14px 34px rgba(2, 6, 23, 0.28);
}
.search-icon {
  color: var(--accent);
  font-size: 15px;
  flex: none;
}
input {
  flex: 1;
  min-width: 0;
  height: 100%;
  border: 0;
  outline: none;
  background: transparent;
  color: #0f172a;
  font-size: 14px;
  padding: 0 10px;
}
input::placeholder {
  color: #94a3b8;
}
input::-webkit-search-cancel-button {
  display: none;
}
.clear-btn {
  width: 24px;
  height: 24px;
  border: 0;
  border-radius: 50%;
  background: #eef2f7;
  color: #64748b;
  cursor: pointer;
  display: grid;
  place-items: center;
  font-size: 10px;
}
.slash-hint {
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #94a3b8;
  border-radius: 5px;
  font-size: 10px;
  padding: 1px 6px;
  font-family: inherit;
}
kbd {
  font-family: inherit;
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 5px;
  padding: 0 5px;
  font-size: 10px;
}
.engine-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 48px;
  padding: 0 16px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  backdrop-filter: blur(8px);
  white-space: nowrap;
  transition: background 0.18s ease, transform 0.18s ease;
}
.engine-btn:hover {
  background: rgba(255, 255, 255, 0.18);
  transform: translateY(-1px);
}
.engine-icon {
  width: 22px;
  height: 22px;
  border-radius: 7px;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.92);
  color: #1e3a8a;
  font-size: 10px;
  font-weight: 800;
}
.engine-btn i {
  font-size: 10px;
  opacity: 0.7;
}
.search-tip {
  margin: 12px 0 0;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.58);
}
@media (max-width: 700px) {
  .search-panel {
    min-height: 0;
    border-radius: 18px;
  }
  .theme-toggle {
    top: 13px;
    right: 14px;
    height: 28px;
    padding: 0 9px;
    font-size: 9.5px;
  }
  .panel-content {
    padding: 20px 18px;
  }
  h1 {
    margin-bottom: 14px;
    font-size: 19px;
  }
  .search-row {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  .engine-btn {
    height: 40px;
    justify-content: center;
  }
  .search-tip {
    display: none;
  }
}
</style>
