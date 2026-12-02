<template>
  <section class="weather-card" :class="{ 'is-fallback': !weather }">
    <div class="weather-glow" />
    <div class="weather-head">
      <span class="city"><i class="fa-solid fa-location-dot" /> {{ city || '上海' }}</span>
      <span class="weather-state">
        <i v-if="loading" class="fa-solid fa-circle-notch fa-spin" />
        <template v-else>{{ weather ? '实时天气' : '今日概览' }}</template>
      </span>
    </div>

    <div v-if="weather" class="weather-main">
      <i class="fa-solid weather-icon" :class="weather.icon" />
      <div class="weather-temp">
        <strong>{{ weather.temperature }}<span>°</span></strong>
        <p>{{ weather.text }}</p>
      </div>
    </div>

    <div v-else class="weather-main fallback-main">
      <i class="fa-solid fa-bookmark fallback-icon" />
      <div class="weather-temp">
        <strong>{{ stats.links ?? 0 }}<span>个</span></strong>
        <p>已收藏书签</p>
      </div>
    </div>

    <div v-if="weather" class="weather-stats">
      <div>
        <span>体感</span>
        <strong>{{ weather.apparent }}°</strong>
      </div>
      <div>
        <span>湿度</span>
        <strong>{{ weather.humidity }}%</strong>
      </div>
      <div>
        <span>风速</span>
        <strong>{{ weather.wind }}<small>km/h</small></strong>
      </div>
    </div>
    <div v-else class="weather-stats">
      <div>
        <span>分类</span>
        <strong>{{ stats.categories ?? 0 }}</strong>
      </div>
      <div>
        <span>点击</span>
        <strong>{{ stats.clicks ?? 0 }}</strong>
      </div>
      <div>
        <span>今日访问</span>
        <strong>{{ stats.visits_today ?? 0 }}</strong>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { weatherInfo } from '@/utils/date'

const props = defineProps({
  enabled: { type: [Boolean, String], default: true },
  city: { type: String, default: '上海' },
  lat: { type: [String, Number], default: '31.2304' },
  lon: { type: [String, Number], default: '121.4737' },
  stats: { type: Object, default: () => ({}) },
})

const weather = ref(null)
const loading = ref(true)

const isEnabled = computed(() => props.enabled === true || props.enabled === 'true')

function cacheKey() {
  return `inav_weather_${props.lat}_${props.lon}`
}

function readCache() {
  try {
    const raw = localStorage.getItem(cacheKey())
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (Date.now() - parsed.timestamp > 60 * 60 * 1000) return null
    return parsed.data
  } catch {
    return null
  }
}

function mapWeather(data) {
  const current = data?.current
  if (!current) return null
  const info = weatherInfo(current.weather_code)
  return {
    temperature: Math.round(current.temperature_2m),
    apparent: Math.round(current.apparent_temperature),
    humidity: Math.round(current.relative_humidity_2m),
    wind: Math.round(current.wind_speed_10m),
    text: info.text,
    icon: info.icon,
  }
}

async function loadWeather() {
  if (!isEnabled.value) {
    loading.value = false
    return
  }
  const cached = readCache()
  if (cached) {
    weather.value = cached
    loading.value = false
    return
  }
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), 8000)
  try {
    const url =
      'https://api.open-meteo.com/v1/forecast?' +
      new URLSearchParams({
        latitude: String(props.lat),
        longitude: String(props.lon),
        current:
          'temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m',
        timezone: 'auto',
      })
    const response = await fetch(url, { signal: controller.signal })
    if (!response.ok) throw new Error('weather request failed')
    const data = await response.json()
    const mapped = mapWeather(data)
    if (!mapped) throw new Error('weather payload invalid')
    weather.value = mapped
    localStorage.setItem(
      cacheKey(),
      JSON.stringify({ timestamp: Date.now(), data: mapped })
    )
  } catch {
    weather.value = null
  } finally {
    window.clearTimeout(timeout)
    loading.value = false
  }
}

onMounted(loadWeather)
</script>

<style scoped>
.weather-card {
  position: relative;
  width: 224px;
  flex: none;
  min-height: 196px;
  border-radius: 22px;
  padding: 20px 22px;
  color: #fff;
  background: linear-gradient(150deg, #0c4a6e 0%, #0369a1 52%, #0ea5e9 100%);
  box-shadow: 0 22px 44px rgba(3, 105, 161, 0.24);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.weather-card.is-fallback {
  background: linear-gradient(150deg, #1e3a8a 0%, #1d4ed8 55%, #3b82f6 100%);
  box-shadow: 0 22px 44px rgba(29, 78, 216, 0.24);
}
.weather-glow {
  position: absolute;
  width: 220px;
  height: 220px;
  right: -90px;
  top: -100px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.34), transparent 66%);
}
.weather-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  position: relative;
  z-index: 1;
  font-size: 10px;
  letter-spacing: 0.6px;
  color: rgba(255, 255, 255, 0.78);
}
.city {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-weight: 600;
  white-space: nowrap;
}
.weather-state {
  white-space: nowrap;
  font-size: 9.5px;
  opacity: 0.8;
}
.weather-main {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 12px 0 8px;
}
.weather-icon {
  font-size: 38px;
  color: #fde68a;
  filter: drop-shadow(0 6px 14px rgba(251, 191, 36, 0.28));
}
.fallback-icon {
  color: rgba(255, 255, 255, 0.9);
}
.weather-temp {
  line-height: 1.1;
}
.weather-temp strong {
  font-size: 34px;
  font-weight: 800;
  letter-spacing: -1px;
  font-variant-numeric: tabular-nums;
}
.weather-temp strong span {
  font-size: 16px;
  font-weight: 600;
  opacity: 0.8;
  margin-left: 2px;
}
.weather-temp p {
  margin: 3px 0 0;
  font-size: 11.5px;
  color: rgba(255, 255, 255, 0.8);
}
.weather-stats {
  position: relative;
  z-index: 1;
  margin-top: auto;
  display: flex;
  justify-content: space-between;
  gap: 6px;
  padding-top: 11px;
  border-top: 1px solid rgba(255, 255, 255, 0.16);
}
.weather-stats div {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}
.weather-stats span {
  font-size: 9px;
  color: rgba(255, 255, 255, 0.6);
  white-space: nowrap;
}
.weather-stats strong {
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}
.weather-stats small {
  font-size: 8px;
  font-weight: 500;
  opacity: 0.7;
  margin-left: 1px;
}
@media (max-width: 1180px) {
  .weather-card {
    width: 200px;
  }
}
@media (max-width: 860px) {
  .weather-card {
    width: 100%;
    min-height: 0;
    padding: 16px 18px;
  }
  .weather-main {
    margin: 8px 0;
  }
  .weather-icon {
    font-size: 30px;
  }
}
@media (max-width: 640px) {
  .weather-card {
    padding: 14px;
    border-radius: 16px;
  }
  .weather-head {
    font-size: 9px;
  }
  .weather-main {
    gap: 8px;
    margin: 9px 0 4px;
  }
  .weather-icon {
    font-size: 25px;
  }
  .weather-temp strong {
    font-size: 26px;
  }
  .weather-temp p {
    font-size: 10px;
  }
  .weather-stats {
    padding-top: 8px;
    gap: 3px;
  }
  .weather-stats span {
    font-size: 8px;
  }
  .weather-stats strong {
    font-size: 10px;
  }
}
</style>
