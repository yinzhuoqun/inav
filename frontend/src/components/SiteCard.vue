<template>
  <a
    class="site-card"
    :href="link.url"
    target="_blank"
    rel="noopener noreferrer"
    @click="$emit('open', link)"
    @contextmenu="onContextMenu"
    @mouseenter="onMouseEnter"
    @mouseleave="onMouseLeave"
    @focus="showTip"
    @blur="hideTip"
    @dragstart="onDragStart"
  >
    <span v-if="link.is_private" class="private-dot" title="私密链接">
      <i class="fa-solid fa-lock" />
    </span>
    <FaviconImg :link="link" :size="30" />
    <span class="card-body">
      <span class="card-title">
        <span
          ref="titleTextEl"
          class="card-title-text"
          :class="{ 'is-scrolling': scrollingTitle }"
          :style="titleScrollStyle"
        >
          <span ref="titleInnerEl" class="card-title-inner">{{ link.title }}</span>
        </span>
        <i v-if="link.is_top" class="fa-solid fa-thumbtack top-pin" title="置顶" />
      </span>
      <span v-if="link.description" class="card-desc">{{ link.description }}</span>
      <span v-else class="card-host">{{ hostOf(link.url) }}</span>
    </span>
    <i class="fa-solid fa-arrow-up-right-from-square card-arrow" />

    <Teleport to="body">
      <Transition name="site-tip">
        <div v-if="tip.visible" class="site-tip" :style="tip.style" role="tooltip">
          <div class="site-tip-card">
            <span class="site-tip-title">{{ link.title }}</span>
            <span class="site-tip-desc">{{ link.description }}</span>
          </div>
        </div>
      </Transition>
    </Teleport>
  </a>
</template>

<script setup>
import { onBeforeUnmount, reactive, ref, watch } from 'vue'
import FaviconImg from './FaviconImg.vue'
import { hostOf } from '@/utils/format'

const props = defineProps({
  link: { type: Object, required: true },
  editable: { type: Boolean, default: false },
})
const emit = defineEmits(['open', 'edit'])

function onContextMenu(event) {
  if (!props.editable) return
  event.preventDefault()
  emit('edit', props.link, event)
}

const tip = reactive({ visible: false, style: {} })
let tipTimer = null

function showTip(event) {
  if (!props.link.description) return
  clearTimeout(tipTimer)
  const rect = event.currentTarget.getBoundingClientRect()
  const below = rect.top < 96
  tip.style = {
    left: `${rect.left + rect.width / 2}px`,
    top: `${below ? rect.bottom + 10 : rect.top - 10}px`,
    transform: below ? 'translate(-50%, 0)' : 'translate(-50%, -100%)',
  }
  tipTimer = setTimeout(() => {
    tip.visible = true
  }, 160)
}

function hideTip() {
  clearTimeout(tipTimer)
  tip.visible = false
}

const titleTextEl = ref(null)
const titleInnerEl = ref(null)
const scrollingTitle = ref(false)
const titleScrollStyle = ref({})

function startTitleScroll() {
  const box = titleTextEl.value
  const inner = titleInnerEl.value
  if (!box || !inner) return
  const distance = inner.offsetWidth - box.clientWidth
  if (distance <= 1) return
  const duration = Math.max(900, Math.min(8000, Math.round(distance * 22)))
  titleScrollStyle.value = {
    '--title-scroll-distance': `${distance}px`,
    '--title-scroll-duration': `${duration}ms`,
  }
  scrollingTitle.value = true
}

function stopTitleScroll() {
  scrollingTitle.value = false
  titleScrollStyle.value = {}
}

function onMouseEnter(event) {
  showTip(event)
  startTitleScroll()
}

function onMouseLeave() {
  hideTip()
  stopTitleScroll()
}

function onDragStart() {
  hideTip()
  stopTitleScroll()
}

watch(
  () => props.link?.id,
  () => stopTitleScroll()
)

onBeforeUnmount(() => clearTimeout(tipTimer))
</script>

<style scoped>
.site-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 12px;
  background: #f6f8fb;
  border: 1px solid transparent;
  transition: transform 0.2s ease, background 0.2s ease, box-shadow 0.2s ease,
    border-color 0.2s ease;
  overflow: hidden;
}
.site-card::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.22), transparent 55%);
  opacity: 0;
  transition: opacity 0.2s ease;
  pointer-events: none;
}
.site-card:hover {
  transform: translateY(-2px);
  background: var(--accent);
  border-color: color-mix(in srgb, var(--accent), #000 8%);
  box-shadow: 0 10px 22px color-mix(in srgb, var(--accent) 28%, transparent);
}
.site-card:hover::after {
  opacity: 1;
}
.site-card:hover .card-title,
.site-card:hover .card-desc,
.site-card:hover .card-host {
  color: #fff;
}
.site-card:hover .card-desc,
.site-card:hover .card-host {
  opacity: 0.82;
}
.site-card:hover .card-arrow {
  opacity: 1;
  transform: translate(1px, -1px);
}
.site-card:hover :deep(.favicon.has-image) {
  background: #fff !important;
}
.card-body {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.card-title {
  font-size: 13.5px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.35;
  display: flex;
  align-items: center;
  gap: 5px;
  overflow: hidden;
  white-space: nowrap;
  transition: color 0.2s ease;
}
.card-title-text {
  display: block;
  flex: 0 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.card-title-text.is-scrolling {
  text-overflow: clip;
}
.card-title-inner {
  display: inline-block;
  white-space: nowrap;
  transition: transform 0.22s ease;
}
.card-title-text.is-scrolling .card-title-inner {
  transform: translateX(calc(-1 * var(--title-scroll-distance, 0px)));
  transition: transform var(--title-scroll-duration, 1.2s) ease-in-out;
}
.top-pin {
  font-size: 9px;
  color: #f59e0b;
  flex: none;
}
.site-card:hover .top-pin {
  color: #fde68a;
}
.card-desc {
  font-size: 11.5px;
  color: #8a97a8;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  transition: color 0.2s ease, opacity 0.2s ease;
}
.card-host {
  font-size: 11px;
  color: #a3aebd;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.card-arrow {
  position: absolute;
  right: 10px;
  top: 9px;
  font-size: 9px;
  color: #fff;
  opacity: 0;
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.private-dot {
  position: absolute;
  right: 8px;
  top: 8px;
  font-size: 9px;
  color: #94a3b8;
}
.site-card:hover .private-dot {
  color: #fff;
}
.site-tip {
  position: fixed;
  z-index: 80;
  max-width: 280px;
  pointer-events: none;
}
.site-tip-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 9px 12px;
  border-radius: 11px;
  background: rgba(15, 23, 42, 0.94);
  border: 1px solid rgba(148, 163, 184, 0.18);
  box-shadow: 0 14px 34px rgba(2, 6, 23, 0.32);
  backdrop-filter: blur(10px);
  color: #f1f5f9;
  line-height: 1.55;
  word-break: break-word;
}
.site-tip-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 700;
  color: #fff;
}
.site-tip-title::before {
  content: '';
  flex: none;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 8px var(--accent);
}
.site-tip-desc {
  font-size: 11.5px;
  color: #cbd5e1;
}
.site-tip-enter-active,
.site-tip-leave-active {
  transition: opacity 0.16s ease;
}
.site-tip-enter-from,
.site-tip-leave-to {
  opacity: 0;
}
@media (max-width: 640px) {
  .card-title {
    align-items: flex-start;
    white-space: normal;
  }
  .card-title-text {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    white-space: normal;
    line-height: 1.3;
  }
  .card-title-inner {
    display: inline;
    white-space: normal;
  }
  .top-pin {
    display: none;
  }
  .card-desc {
    -webkit-line-clamp: 2;
  }
}
</style>
