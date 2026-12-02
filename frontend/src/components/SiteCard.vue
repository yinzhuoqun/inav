<template>
  <a
    class="site-card"
    :href="link.url"
    target="_blank"
    rel="noopener noreferrer"
    :title="link.description || link.title"
    @click="$emit('open', link)"
  >
    <span v-if="link.is_private" class="private-dot" title="私密链接">
      <i class="fa-solid fa-lock" />
    </span>
    <FaviconImg :link="link" :size="34" />
    <span class="card-body">
      <span class="card-title">
        {{ link.title }}
        <i v-if="link.is_top" class="fa-solid fa-thumbtack top-pin" title="置顶" />
      </span>
      <span v-if="link.description" class="card-desc">{{ link.description }}</span>
      <span v-else class="card-host">{{ hostOf(link.url) }}</span>
    </span>
    <i class="fa-solid fa-arrow-up-right-from-square card-arrow" />
  </a>
</template>

<script setup>
import FaviconImg from './FaviconImg.vue'
import { hostOf } from '@/utils/format'

defineProps({
  link: { type: Object, required: true },
})
defineEmits(['open'])
</script>

<style scoped>
.site-card {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 12px 13px;
  min-height: 62px;
  border-radius: 13px;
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
.site-card:hover :deep(.favicon) {
  background: #fff !important;
}
.card-body {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-top: 1px;
}
.card-title {
  font-size: 14px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.35;
  display: flex;
  align-items: center;
  gap: 5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color 0.2s ease;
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
  font-size: 12px;
  color: #8a97a8;
  line-height: 1.45;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  transition: color 0.2s ease, opacity 0.2s ease;
}
.card-host {
  font-size: 11.5px;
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
@media (max-width: 640px) {
  .card-title {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    white-space: normal;
    overflow: hidden;
    line-height: 1.3;
  }
  .top-pin {
    display: none;
  }
  .card-desc {
    -webkit-line-clamp: 2;
  }
}
</style>
