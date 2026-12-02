<template>
  <span class="category-icon" :style="{ width: `${size}px`, height: `${size}px` }">
    <img v-if="isImage" :src="icon" alt="" />
    <i v-else :class="iconClass" />
  </span>
</template>

<script setup>
import { computed } from 'vue'
import { normalizeIcon } from '@/utils/icons'

const props = defineProps({
  icon: { type: String, default: '' },
  size: { type: Number, default: 34 },
})

const isImage = computed(() => /^https?:\/\//i.test(props.icon || ''))
const iconClass = computed(() => normalizeIcon(props.icon))
</script>

<style scoped>
.category-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  border-radius: 10px;
  background: color-mix(in srgb, var(--accent) 10%, #fff);
  color: var(--accent);
  font-size: 16px;
}
.category-icon img {
  width: 70%;
  height: 70%;
  object-fit: contain;
}
</style>
