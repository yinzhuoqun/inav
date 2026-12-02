<template>
  <section class="clock-card">
    <div class="clock-glow" />
    <div class="clock-head">
      <span><i class="fa-regular fa-clock" /> LOCAL TIME</span>
      <span class="live-dot" />
    </div>
    <div class="clock-time mono">{{ clock }}</div>
    <div class="clock-date">{{ dateText }}</div>
    <div class="clock-meta">
      <span>{{ weekday }}</span>
      <span class="meta-divider" />
      <span>{{ lunar }}</span>
    </div>
    <div class="clock-rings">
      <span /><span /><span />
    </div>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { formatClock, formatDateCn, weekdayCn } from '@/utils/format'
import { lunarLabel } from '@/utils/date'

const now = ref(new Date())
let timer = null
let lunarTimer = null
const lunar = ref(lunarLabel(now.value))

const clock = computed(() => formatClock(now.value))
const dateText = computed(() => formatDateCn(now.value))
const weekday = computed(() => weekdayCn(now.value))

onMounted(() => {
  timer = window.setInterval(() => {
    now.value = new Date()
  }, 1000)
  lunarTimer = window.setInterval(() => {
    lunar.value = lunarLabel(now.value)
  }, 60000)
})

onBeforeUnmount(() => {
  window.clearInterval(timer)
  window.clearInterval(lunarTimer)
})
</script>

<style scoped>
.clock-card {
  position: relative;
  width: 224px;
  flex: none;
  min-height: 196px;
  border-radius: 22px;
  padding: 20px 22px;
  color: #fff;
  background: linear-gradient(150deg, #0f766e 0%, #059669 55%, #10b981 100%);
  box-shadow: 0 22px 44px rgba(5, 150, 105, 0.26);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.clock-glow {
  position: absolute;
  width: 240px;
  height: 240px;
  right: -110px;
  top: -100px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.35), transparent 66%);
}
.clock-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 9.5px;
  letter-spacing: 1.8px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.68);
  position: relative;
  z-index: 1;
}
.clock-head i {
  margin-right: 4px;
}
.live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #bbf7d0;
  box-shadow: 0 0 0 4px rgba(187, 247, 208, 0.18);
  animation: pulse 2s ease-in-out infinite;
}
.clock-time {
  position: relative;
  z-index: 1;
  margin-top: auto;
  font-size: 36px;
  font-weight: 800;
  letter-spacing: 1px;
  line-height: 1.05;
  text-shadow: 0 4px 18px rgba(0, 0, 0, 0.16);
}
.clock-date {
  position: relative;
  z-index: 1;
  margin-top: 7px;
  font-size: 13px;
  font-weight: 600;
  opacity: 0.92;
}
.clock-meta {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.78);
  flex-wrap: wrap;
}
.meta-divider {
  width: 1px;
  height: 10px;
  background: rgba(255, 255, 255, 0.32);
}
.clock-rings {
  position: absolute;
  right: -30px;
  bottom: -44px;
  width: 140px;
  height: 140px;
  pointer-events: none;
}
.clock-rings span {
  position: absolute;
  inset: 0;
  border: 1px solid rgba(255, 255, 255, 0.16);
  border-radius: 50%;
}
.clock-rings span:nth-child(2) {
  inset: 20px;
  border-color: rgba(255, 255, 255, 0.12);
}
.clock-rings span:nth-child(3) {
  inset: 40px;
  border-color: rgba(255, 255, 255, 0.1);
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.45;
  }
}
@media (max-width: 1180px) {
  .clock-card {
    width: 200px;
  }
}
@media (max-width: 860px) {
  .clock-card {
    width: 100%;
    min-height: 0;
    padding: 16px 18px;
  }
  .clock-time {
    margin-top: 12px;
    font-size: 30px;
  }
}
@media (max-width: 640px) {
  .clock-card {
    padding: 14px;
    border-radius: 16px;
  }
  .clock-head {
    font-size: 8px;
    letter-spacing: 1px;
  }
  .clock-time {
    margin-top: 10px;
    font-size: 27px;
  }
  .clock-date {
    font-size: 11px;
    margin-top: 5px;
  }
  .clock-meta {
    font-size: 9px;
    gap: 5px;
    margin-top: 6px;
  }
}
</style>
