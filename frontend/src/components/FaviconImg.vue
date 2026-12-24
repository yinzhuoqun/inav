<template>
  <span
    class="favicon"
    :class="{ 'has-image': Boolean(currentSource) }"
    :style="{
      width: `${size}px`,
      height: `${size}px`,
      background: exhausted ? gradientOf(link?.title || '') : 'transparent',
      borderRadius: `${Math.max(6, Math.round(size * 0.24))}px`,
    }"
  >
    <img
      v-if="currentSource"
      :src="currentSource"
      alt=""
      loading="lazy"
      referrerpolicy="no-referrer"
      @error="nextSource"
    />
    <span v-else class="letter" :style="{ fontSize: `${Math.round(size * 0.44)}px` }">
      {{ initialOf(link) }}
    </span>
  </span>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { faviconSources, gradientOf, initialOf } from '@/utils/icons'

const props = defineProps({
  link: { type: Object, default: () => ({}) },
  size: { type: Number, default: 28 },
})

const sources = computed(() => faviconSources(props.link))
const index = ref(0)
const exhausted = ref(false)

const currentSource = computed(() => {
  if (exhausted.value) return ''
  return sources.value[index.value] || ''
})

function nextSource() {
  if (index.value + 1 < sources.value.length) {
    index.value += 1
  } else {
    exhausted.value = true
  }
}

watch(
  () => sources.value.join('\n'),
  () => {
    index.value = 0
    exhausted.value = false
  }
)
</script>

<style scoped>
.favicon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  overflow: hidden;
  color: #fff;
  box-shadow: 0 0 0 1px rgba(15, 23, 42, 0.04) inset;
}
.favicon img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}
.letter {
  font-weight: 700;
  line-height: 1;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.18);
}
</style>
