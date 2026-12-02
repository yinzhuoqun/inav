<template>
  <div class="page settings-page">
    <div class="page-head">
      <div>
        <h1>站点设置</h1>
        <p>配置站点信息、外观主题与天气组件</p>
      </div>
      <div class="head-actions">
        <el-button plain round :loading="loading" @click="load">撤销修改</el-button>
        <el-button type="primary" round :loading="saving" @click="save">
          <i class="fa-solid fa-check" /> 保存设置
        </el-button>
      </div>
    </div>

    <div v-loading="loading" class="settings-grid">
      <section class="panel settings-panel">
        <el-tabs v-model="activeTab" class="settings-tabs">
          <el-tab-pane label="站点信息" name="site">
            <div class="tab-head">
              <h2>基础信息</h2>
              <p>这些内容会显示在前台首页的标题、页脚与浏览器标签中。</p>
            </div>
            <el-form label-position="top" class="settings-form">
              <div class="form-grid">
                <el-form-item label="站点名称">
                  <el-input v-model="form.site_name" maxlength="40" placeholder="iNav" />
                </el-form-item>
                <el-form-item label="站点副标题">
                  <el-input v-model="form.site_subtitle" maxlength="40" placeholder="书签管理" />
                </el-form-item>
              </div>
              <div class="form-grid">
                <el-form-item label="Logo 文字">
                  <el-input v-model="form.logo_text" maxlength="20" placeholder="显示在侧边栏顶部" />
                </el-form-item>
                <el-form-item label="搜索引擎">
                  <el-select v-model="form.search_engine" style="width: 100%">
                    <el-option
                      v-for="(engine, key) in searchEngines"
                      :key="key"
                      :label="`${engine.name}（${key}）`"
                      :value="key"
                    />
                  </el-select>
                </el-form-item>
              </div>
              <el-form-item label="首页主标题">
                <el-input v-model="form.home_title" maxlength="80" placeholder="我的书签，一处部署，随处访问" />
              </el-form-item>
              <el-form-item label="站点描述">
                <el-input
                  v-model="form.site_description"
                  type="textarea"
                  :rows="3"
                  maxlength="200"
                  show-word-limit
                  placeholder="用于 SEO 描述与分享卡片"
                />
              </el-form-item>
              <div class="form-grid">
                <el-form-item label="页脚文字">
                  <el-input v-model="form.footer_text" maxlength="100" placeholder="Powered by iNav" />
                </el-form-item>
                <el-form-item label="备案号">
                  <el-input v-model="form.icp" maxlength="60" placeholder="例如：京ICP备xxxxxxxx号" />
                </el-form-item>
              </div>
              <el-form-item label="首页公告">
                <el-input
                  v-model="form.announcement"
                  type="textarea"
                  :rows="2"
                  maxlength="200"
                  show-word-limit
                  placeholder="可选，非空时会显示在首页搜索栏下方"
                />
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="外观主题" name="appearance">
            <div class="tab-head">
              <h2>外观主题</h2>
              <p>调整品牌色与搜索面板的渐变风格，保存后立即应用到前台。</p>
            </div>

            <div class="setting-block">
              <label class="block-label">品牌主色</label>
              <div class="color-row">
                <button
                  v-for="color in colorPresets"
                  :key="color"
                  type="button"
                  class="color-dot"
                  :class="{ active: form.theme_color === color }"
                  :style="{ background: color }"
                  :title="color"
                  @click="form.theme_color = color"
                />
                <el-color-picker v-model="form.theme_color" />
                <span class="color-value">{{ form.theme_color }}</span>
              </div>
              <p class="block-tip">主色会影响按钮、链接、高亮与悬停效果。</p>
            </div>

            <div class="setting-block">
              <label class="block-label">搜索面板风格</label>
              <div class="style-grid">
                <button
                  v-for="style in headerStyles"
                  :key="style"
                  type="button"
                  class="style-option"
                  :class="[`style-${style}`, { active: form.header_style === style }]"
                  @click="form.header_style = style"
                >
                  <span class="style-preview">
                    <i class="style-glow" />
                    <i class="style-bar" />
                    <i class="style-bar short" />
                  </span>
                  <span class="style-name">
                    {{ styleNames[style] || style }}
                    <i v-if="form.header_style === style" class="fa-solid fa-circle-check" />
                  </span>
                </button>
              </div>
            </div>

            <div class="setting-block">
              <div class="inline-switch">
                <div>
                  <label class="block-label">显示站点统计</label>
                  <p class="block-tip">在侧边栏底部显示书签数、点击量与今日访问。</p>
                </div>
                <el-switch v-model="showStats" />
              </div>
            </div>
          </el-tab-pane>

          <el-tab-pane label="天气组件" name="weather">
            <div class="tab-head">
              <h2>天气组件</h2>
              <p>通过 Open-Meteo 免费接口展示实时天气，无需 API Key。</p>
            </div>
            <div class="inline-switch weather-toggle">
              <div>
                <label class="block-label">启用天气卡片</label>
                <p class="block-tip">关闭后，首页右上角卡片会显示站点数据概览。</p>
              </div>
              <el-switch v-model="weatherEnabled" />
            </div>

            <el-form label-position="top" class="settings-form" :disabled="!weatherEnabled">
              <div class="weather-locator">
                <div class="locator-head">
                  <span class="block-label">快速选择地区</span>
                  <span class="locator-tip">搜索城市名称，或让浏览器自动定位</span>
                </div>
                <div class="locator-row">
                  <el-input
                    v-model="cityQuery"
                    placeholder="搜索城市，例如：杭州、上海、Tokyo"
                    clearable
                    @keyup.enter="searchCity"
                  >
                    <template #prefix><i class="fa-solid fa-magnifying-glass" /></template>
                  </el-input>
                  <el-button type="primary" plain round :loading="searchingCity" @click="searchCity">
                    搜索
                  </el-button>
                  <el-button round :loading="locating" @click="useCurrentLocation">
                    <i class="fa-solid fa-location-crosshairs" /> 自动定位
                  </el-button>
                </div>

                <div v-if="cityResults.length" class="city-results">
                  <button
                    v-for="item in cityResults"
                    :key="item.id || `${item.latitude},${item.longitude}`"
                    type="button"
                    class="city-result"
                    @click="applyCity(item)"
                  >
                    <span class="city-name">{{ item.name }}</span>
                    <span class="city-region">
                      {{ [item.admin1, item.country].filter(Boolean).join(' · ') || '—' }}
                    </span>
                    <span class="city-coords">
                      {{ Number(item.latitude).toFixed(2) }}, {{ Number(item.longitude).toFixed(2) }}
                    </span>
                  </button>
                </div>

                <p class="locator-hint">
                  自动定位需要浏览器授权；通过内网 HTTP 地址访问时可能不可用，此时请直接用城市搜索。
                </p>
              </div>

              <div class="form-grid three">
                <el-form-item label="城市名称">
                  <el-input v-model="form.weather_city" maxlength="20" placeholder="上海" />
                </el-form-item>
                <el-form-item label="纬度">
                  <el-input v-model="form.weather_lat" placeholder="31.2304" />
                </el-form-item>
                <el-form-item label="经度">
                  <el-input v-model="form.weather_lon" placeholder="121.4737" />
                </el-form-item>
              </div>
              <div class="weather-note">
                <i class="fa-solid fa-circle-info" />
                <div>
                  <strong>坐标已经自动填好了？</strong>
                  <p>选择城市或定位后，城市名称与经纬度会自动填入上面的表单，点击「保存设置」即可生效；也可以手动微调坐标。</p>
                </div>
              </div>
            </el-form>
          </el-tab-pane>
        </el-tabs>

        <div class="settings-footer">
          <span><i class="fa-regular fa-floppy-disk" /> 设置保存在数据库中，切换设备也会生效</span>
          <el-button type="primary" round :loading="saving" @click="save">保存设置</el-button>
        </div>
      </section>

      <aside class="settings-aside">
        <section class="panel preview-panel">
          <div class="preview-head">实时预览</div>
          <div class="preview-site" :class="`preview-${form.header_style}`">
            <span class="preview-logo">{{ form.logo_text || form.site_name || 'iNav' }}</span>
            <span class="preview-sub">{{ form.site_subtitle || '书签管理' }}</span>
            <div class="preview-search">
              <i class="fa-solid fa-magnifying-glass" :style="{ color: form.theme_color }" />
              <span>搜索书签…</span>
              <em :style="{ background: form.theme_color }">{{ engineLabel }}</em>
            </div>
          </div>
          <div class="preview-meta">
            <span class="preview-color" :style="{ background: form.theme_color }" />
            <span>{{ form.theme_color }}</span>
            <span class="preview-dot">·</span>
            <span>{{ styleNames[form.header_style] || form.header_style }}</span>
          </div>
        </section>

        <section class="panel tips-panel">
          <div class="preview-head">配置提示</div>
          <ul class="tips-list">
            <li><i class="fa-solid fa-database" /> 数据库切换请修改 <code>config.yaml</code> 后重启服务。</li>
            <li><i class="fa-solid fa-key" /> 请在「个人中心」修改默认管理员密码。</li>
            <li><i class="fa-solid fa-cloud" /> 天气数据来自 Open-Meteo，需要服务器可访问外网。</li>
            <li><i class="fa-solid fa-shield-halved" /> 私密分类与链接仅登录管理员可见。</li>
          </ul>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { settingApi, errorMessage } from '@/api'

const loading = ref(true)
const saving = ref(false)
const activeTab = ref('site')
const searchEngines = ref({})
const headerStyles = ref(['midnight', 'ocean', 'forest', 'sunset', 'plum'])
const original = ref({})
const cityQuery = ref('')
const cityResults = ref([])
const searchingCity = ref(false)
const locating = ref(false)

const form = reactive({
  site_name: 'iNav',
  site_subtitle: '书签管理',
  site_description: '',
  site_keywords: '',
  logo_text: 'iNav',
  home_title: '',
  footer_text: '',
  icp: '',
  announcement: '',
  search_engine: 'baidu',
  theme_color: '#1E9FFF',
  header_style: 'midnight',
  weather_enabled: 'true',
  weather_city: '上海',
  weather_lat: '31.2304',
  weather_lon: '121.4737',
  show_stats: 'true',
})

const colorPresets = ['#1E9FFF', '#0EA5E9', '#10B981', '#8B5CF6', '#F59E0B', '#EF4444', '#EC4899', '#0F172A']
const styleNames = {
  midnight: '午夜深蓝',
  ocean: '深海青蓝',
  forest: '森林墨绿',
  sunset: '落日橙红',
  plum: '星空紫',
}

const engineLabel = computed(() => searchEngines.value[form.search_engine]?.name || '百度')

const weatherEnabled = computed({
  get: () => form.weather_enabled === 'true',
  set: (value) => {
    form.weather_enabled = value ? 'true' : 'false'
  },
})

const showStats = computed({
  get: () => form.show_stats === 'true',
  set: (value) => {
    form.show_stats = value ? 'true' : 'false'
  },
})

function assignValues(values) {
  for (const key of Object.keys(form)) {
    if (values[key] !== undefined && values[key] !== null) {
      form[key] = String(values[key])
    }
  }
}

async function load() {
  loading.value = true
  try {
    const { data } = await settingApi.get()
    searchEngines.value = data.search_engines || {}
    headerStyles.value = data.header_styles || headerStyles.value
    assignValues(data.values || {})
    cityQuery.value = form.weather_city || ''
    original.value = { ...form }
  } catch (err) {
    ElMessage.error(errorMessage(err, '加载设置失败'))
  } finally {
    loading.value = false
  }
}

function fetchWithTimeout(url, timeout = 8000) {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeout)
  return fetch(url, { signal: controller.signal }).finally(() => window.clearTimeout(timer))
}

async function searchCity() {
  const query = cityQuery.value.trim()
  if (!query) {
    ElMessage.warning('请输入城市名称')
    return
  }
  searchingCity.value = true
  try {
    const response = await fetchWithTimeout(
      `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(query)}&count=6&language=zh&format=json`
    )
    if (!response.ok) throw new Error('geocoding failed')
    const data = await response.json()
    cityResults.value = (data.results || []).filter(
      (item) => item.latitude != null && item.longitude != null
    )
    if (!cityResults.value.length) {
      ElMessage.warning('没有找到这个城市，试试城市英文名或更短的关键词')
    }
  } catch {
    ElMessage.error('城市搜索失败，请检查网络，或手动填写经纬度')
  } finally {
    searchingCity.value = false
  }
}

function applyCity(item) {
  form.weather_city = item.name
  form.weather_lat = Number(item.latitude).toFixed(4)
  form.weather_lon = Number(item.longitude).toFixed(4)
  cityQuery.value = item.name
  cityResults.value = []
  ElMessage.success(`已填入 ${item.name}，点击「保存设置」生效`)
}

async function reverseGeocode(latitude, longitude) {
  const response = await fetchWithTimeout(
    `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${latitude}&longitude=${longitude}&localityLanguage=zh`
  )
  if (!response.ok) throw new Error('reverse geocode failed')
  const data = await response.json()
  return data.city || data.locality || data.principalSubdivision || ''
}

function useCurrentLocation() {
  if (locating.value) return
  if (!window.isSecureContext) {
    ElMessage.warning('浏览器定位需要 HTTPS 或 localhost 环境；内网 HTTP 地址请使用城市搜索')
    return
  }
  if (!navigator.geolocation) {
    ElMessage.warning('当前浏览器不支持定位，请使用城市搜索')
    return
  }
  locating.value = true
  navigator.geolocation.getCurrentPosition(
    async (position) => {
      try {
        const latitude = position.coords.latitude
        const longitude = position.coords.longitude
        let city = ''
        try {
          city = await reverseGeocode(latitude, longitude)
        } catch {
          city = ''
        }
        form.weather_city = city || '当前位置'
        form.weather_lat = latitude.toFixed(4)
        form.weather_lon = longitude.toFixed(4)
        cityQuery.value = form.weather_city
        cityResults.value = []
        ElMessage.success(
          city
            ? `已定位到 ${city}，点击「保存设置」生效`
            : '已获取坐标，城市名解析失败，可手动填写'
        )
      } finally {
        locating.value = false
      }
    },
    (error) => {
      locating.value = false
      const messages = {
        1: '定位权限被拒绝，请允许浏览器获取位置',
        2: '无法获取当前位置，请使用城市搜索',
        3: '定位超时，请重试或使用城市搜索',
      }
      ElMessage.warning(messages[error.code] || '定位失败，请使用城市搜索')
    },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 }
  )
}

function validate() {
  const lat = Number(form.weather_lat)
  const lon = Number(form.weather_lon)
  if (form.weather_lat !== '' && (Number.isNaN(lat) || lat < -90 || lat > 90)) {
    ElMessage.warning('纬度必须是 -90 ~ 90 之间的数字')
    activeTab.value = 'weather'
    return false
  }
  if (form.weather_lon !== '' && (Number.isNaN(lon) || lon < -180 || lon > 180)) {
    ElMessage.warning('经度必须是 -180 ~ 180 之间的数字')
    activeTab.value = 'weather'
    return false
  }
  if (!/^#[0-9a-fA-F]{6}$/.test(form.theme_color)) {
    ElMessage.warning('主题色必须是 #RRGGBB 格式')
    activeTab.value = 'appearance'
    return false
  }
  return true
}

async function save() {
  if (!validate()) return
  saving.value = true
  try {
    const { data } = await settingApi.update({ ...form })
    assignValues(data.values || {})
    original.value = { ...form }
    document.documentElement.style.setProperty('--accent', form.theme_color)
    ElMessage.success('设置已保存')
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.head-actions i {
  margin-right: 4px;
}
.settings-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 15px;
  align-items: start;
}
.settings-panel {
  overflow: hidden;
}
.settings-tabs :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 22px;
  border-bottom: 1px solid #e8edf4;
}
.settings-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}
.settings-tabs :deep(.el-tabs__item) {
  height: 52px;
  font-size: 12.5px;
  font-weight: 500;
  color: #64748b;
}
.settings-tabs :deep(.el-tabs__item.is-active) {
  color: var(--accent);
  font-weight: 600;
}
.settings-tabs :deep(.el-tabs__content) {
  padding: 24px 24px 6px;
}
.tab-head {
  margin-bottom: 20px;
}
.tab-head h2 {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
}
.tab-head p {
  margin: 4px 0 0;
  font-size: 11.5px;
  color: #94a3b8;
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}
.form-grid.three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.settings-form :deep(.el-form-item__label) {
  font-size: 11.5px;
  padding-bottom: 4px;
  color: #475467;
}
.setting-block {
  padding: 16px 0;
  border-top: 1px dashed #eef2f7;
}
.setting-block:first-of-type {
  border-top: 0;
  padding-top: 0;
}
.block-label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  margin-bottom: 9px;
}
.block-tip {
  margin: 6px 0 0;
  font-size: 10.5px;
  color: #a3aebd;
  line-height: 1.6;
}
.color-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.color-dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px #e2e8f0;
  cursor: pointer;
  padding: 0;
  transition: transform 0.15s ease;
}
.color-dot:hover {
  transform: scale(1.1);
}
.color-dot.active {
  box-shadow: 0 0 0 2px var(--accent);
}
.color-value {
  font-size: 10.5px;
  color: #94a3b8;
  font-family: monospace;
}
.style-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 8px;
}
.style-option {
  border: 1px solid #e6ebf2;
  border-radius: 11px;
  background: #fff;
  padding: 6px;
  cursor: pointer;
  text-align: left;
  transition: all 0.16s ease;
}
.style-option:hover {
  border-color: #cbd5e1;
}
.style-option.active {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 18%, transparent);
}
.style-preview {
  position: relative;
  display: block;
  height: 54px;
  border-radius: 7px;
  overflow: hidden;
  background: linear-gradient(120deg, #0f172a, #334155);
  padding: 12px 9px;
}
.style-ocean .style-preview {
  background: linear-gradient(120deg, #082f49, #0e7490);
}
.style-forest .style-preview {
  background: linear-gradient(120deg, #052e16, #0f766e);
}
.style-sunset .style-preview {
  background: linear-gradient(120deg, #431407, #be123c);
}
.style-plum .style-preview {
  background: linear-gradient(120deg, #2e1065, #7e22ce);
}
.style-glow {
  position: absolute;
  width: 70px;
  height: 70px;
  border-radius: 50%;
  right: -18px;
  top: -30px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.5), transparent 68%);
}
.style-bar {
  position: relative;
  display: block;
  width: 64%;
  height: 5px;
  border-radius: 3px;
  background: rgba(255, 255, 255, 0.7);
  margin-bottom: 5px;
}
.style-bar.short {
  width: 42%;
  background: rgba(255, 255, 255, 0.28);
}
.style-name {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 5px 3px 1px;
  font-size: 10px;
  color: #64748b;
}
.style-name i {
  color: var(--accent);
  font-size: 9px;
}
.inline-switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.weather-toggle {
  padding: 14px 16px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #eef2f7;
  margin-bottom: 18px;
}
.weather-locator {
  padding: 14px 16px;
  margin-bottom: 18px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #eef2f7;
}
.locator-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.locator-head .block-label {
  margin-bottom: 0;
}
.locator-tip {
  font-size: 10px;
  color: #a3aebd;
}
.locator-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.locator-row :deep(.el-input) {
  flex: 1;
}
.locator-row .el-button {
  margin-left: 0;
  white-space: nowrap;
}
.city-results {
  margin-top: 8px;
  max-height: 190px;
  overflow-y: auto;
  border: 1px solid #e6ebf2;
  border-radius: 10px;
  background: #fff;
}
.city-result {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 8px 10px;
  border: 0;
  border-top: 1px solid #f1f5f9;
  background: #fff;
  cursor: pointer;
  text-align: left;
  font-family: inherit;
}
.city-result:first-child {
  border-top: 0;
}
.city-result:hover {
  background: #f0f9ff;
}
.city-name {
  font-size: 11.5px;
  font-weight: 600;
  color: #334155;
}
.city-region {
  flex: 1;
  min-width: 0;
  font-size: 10px;
  color: #94a3b8;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.city-coords {
  font-size: 9.5px;
  color: #b0bccb;
  font-variant-numeric: tabular-nums;
}
.locator-hint {
  margin: 8px 0 0;
  font-size: 10px;
  line-height: 1.6;
  color: #a3aebd;
}
.weather-note {
  display: flex;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #f0f9ff;
  border: 1px solid #e0f2fe;
  color: #0369a1;
}
.weather-note i {
  margin-top: 3px;
  font-size: 12px;
}
.weather-note strong {
  font-size: 11.5px;
}
.weather-note p {
  margin: 3px 0 0;
  font-size: 10.5px;
  line-height: 1.65;
  color: #4b7f9a;
}
.settings-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 24px;
  border-top: 1px solid #e8edf4;
  background: #fbfcfe;
}
.settings-footer span {
  font-size: 10.5px;
  color: #a3aebd;
}
.settings-aside {
  display: flex;
  flex-direction: column;
  gap: 15px;
  position: sticky;
  top: 84px;
}
.preview-panel {
  overflow: hidden;
}
.preview-head {
  padding: 13px 16px;
  font-size: 11.5px;
  font-weight: 700;
  color: #475467;
  border-bottom: 1px solid #eef2f7;
}
.preview-site {
  margin: 14px;
  border-radius: 13px;
  padding: 18px 16px;
  color: #fff;
  background: linear-gradient(120deg, #0f172a, #334155);
  position: relative;
  overflow: hidden;
}
.preview-ocean {
  background: linear-gradient(120deg, #082f49, #0e7490);
}
.preview-forest {
  background: linear-gradient(120deg, #052e16, #0f766e);
}
.preview-sunset {
  background: linear-gradient(120deg, #431407, #be123c);
}
.preview-plum {
  background: linear-gradient(120deg, #2e1065, #7e22ce);
}
.preview-logo {
  display: block;
  font-size: 17px;
  font-weight: 800;
  letter-spacing: -0.3px;
}
.preview-sub {
  display: block;
  font-size: 10px;
  color: rgba(255, 255, 255, 0.55);
  margin-top: 1px;
}
.preview-search {
  margin-top: 14px;
  display: flex;
  align-items: center;
  gap: 7px;
  background: #fff;
  border-radius: 7px;
  padding: 7px 9px;
  color: #94a3b8;
  font-size: 9.5px;
}
.preview-search span {
  flex: 1;
}
.preview-search em {
  font-style: normal;
  color: #fff;
  font-size: 8px;
  padding: 2px 6px;
  border-radius: 4px;
}
.preview-meta {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 0 16px 15px;
  font-size: 10px;
  color: #94a3b8;
}
.preview-color {
  width: 10px;
  height: 10px;
  border-radius: 3px;
}
.preview-dot {
  color: #cbd5e1;
}
.tips-panel {
  padding-bottom: 8px;
}
.tips-list {
  list-style: none;
  margin: 0;
  padding: 12px 16px 14px;
  display: flex;
  flex-direction: column;
  gap: 11px;
}
.tips-list li {
  display: flex;
  gap: 8px;
  font-size: 10.5px;
  line-height: 1.6;
  color: #94a3b8;
}
.tips-list i {
  color: #cbd5e1;
  margin-top: 3px;
  font-size: 10px;
}
.tips-list code {
  background: #f1f5f9;
  padding: 0 4px;
  border-radius: 3px;
  color: #475467;
  font-size: 10px;
}
@media (max-width: 1150px) {
  .settings-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .settings-aside {
    position: static;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
}
@media (max-width: 700px) {
  .form-grid,
  .form-grid.three {
    grid-template-columns: minmax(0, 1fr);
  }
  .locator-row {
    flex-wrap: wrap;
  }
  .locator-row :deep(.el-input) {
    flex: 1 1 100%;
  }
  .locator-row .el-button {
    flex: 1;
  }
  .settings-aside {
    grid-template-columns: minmax(0, 1fr);
  }
  .settings-tabs :deep(.el-tabs__content) {
    padding: 18px 16px 4px;
  }
  .settings-footer {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
