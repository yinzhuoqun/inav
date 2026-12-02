import { onBeforeUnmount, onMounted, ref } from 'vue'

/**
 * Lightweight reactive viewport width used by the admin tables to drop
 * low-priority columns on smaller screens instead of clipping them.
 */
export function useViewport() {
  const width = ref(typeof window === 'undefined' ? 1440 : window.innerWidth)
  let frame = 0

  function update() {
    if (frame) cancelAnimationFrame(frame)
    frame = requestAnimationFrame(() => {
      width.value = window.innerWidth
      frame = 0
    })
  }

  onMounted(() => {
    window.addEventListener('resize', update, { passive: true })
  })

  onBeforeUnmount(() => {
    window.removeEventListener('resize', update)
    if (frame) cancelAnimationFrame(frame)
  })

  return width
}
