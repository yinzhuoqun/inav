<template>
  <div class="page dashboard">
    <div class="page-head">
      <div>
        <h1>{{ greeting }}，{{ auth.user?.nickname || auth.user?.username || '管理员' }} 👋</h1>
        <p>{{ todayText }} · 这是你的书签运行概览</p>
      </div>
      <div class="head-actions">
        <el-button :loading="loading" plain round @click="load">
          <i class="fa-solid fa-rotate" /> 刷新
        </el-button>
        <el-button type="primary" round @click="$router.push('/admin/links?new=1')">
          <i class="fa-solid fa-plus" /> 添加链接
        </el-button>
      </div>
    </div>

    <el-alert
      v-if="error"
      :title="error"
      type="error"
      show-icon
      :closable="false"
      class="dash-alert"
    />

    <div class="stat-grid">
      <article v-for="card in statCards" :key="card.key" class="stat-card">
        <div class="stat-top">
          <span class="stat-icon" :style="{ background: card.bg, color: card.color }">
            <i :class="card.icon" />
          </span>
          <span class="stat-label">{{ card.label }}</span>
        </div>
        <div class="stat-value">
          {{ loading && !overview ? '—' : compactNumber(card.value) }}
          <small>{{ card.unit }}</small>
        </div>
        <p class="stat-foot">{{ card.foot }}</p>
      </article>
    </div>

    <div class="chart-grid">
      <section class="panel chart-panel">
        <div class="panel-head">
          <div>
            <h2>访问与点击趋势</h2>
            <p class="sub">最近 7 天的访问量与书签点击量</p>
          </div>
          <div class="trend-legend">
            <span><i class="legend-dot visits" /> 访问</span>
            <span><i class="legend-dot clicks" /> 点击</span>
          </div>
        </div>
        <div class="panel-body">
          <div ref="trendChartRef" class="trend-chart" />
        </div>
      </section>

      <section class="panel distribution-panel">
        <div class="panel-head">
          <div>
            <h2>分类分布</h2>
            <p class="sub">各分类下的书签数量</p>
          </div>
        </div>
        <div class="panel-body">
          <div ref="pieChartRef" class="pie-chart" />
          <div class="distribution-list">
            <div
              v-for="(item, index) in (overview?.distribution || []).slice(0, 8)"
              :key="item.id"
              class="distribution-row"
            >
              <span class="dist-color" :style="{ background: pieColors[index % pieColors.length] }" />
              <span class="dist-name">{{ item.name }}</span>
              <span class="dist-value">{{ item.value }}</span>
            </div>
            <p v-if="!overview?.distribution?.length" class="empty-text">暂无分类数据</p>
          </div>
        </div>
      </section>
    </div>

    <div class="bottom-grid">
      <section class="panel top-panel">
        <div class="panel-head">
          <div>
            <h2>热门书签</h2>
            <p class="sub">按累计点击量排序</p>
          </div>
          <router-link to="/admin/links?sort=clicks" class="panel-link">
            全部链接 <i class="fa-solid fa-arrow-right" />
          </router-link>
        </div>
        <div class="top-list">
          <a
            v-for="(item, index) in overview?.top_links || []"
            :key="item.id"
            class="top-item"
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
          >
            <span class="rank" :class="{ top3: index < 3 }">{{ index + 1 }}</span>
            <FaviconImg :link="item" :size="26" />
            <span class="top-info">
              <strong>{{ item.title }}</strong>
              <em>{{ item.category_name }}</em>
            </span>
            <span class="click-badge">
              <i class="fa-solid fa-arrow-pointer" /> {{ compactNumber(item.clicks) }}
            </span>
          </a>
          <p v-if="!overview?.top_links?.length" class="empty-text">还没有点击数据</p>
        </div>
      </section>

      <section class="panel recent-panel">
        <div class="panel-head">
          <div>
            <h2>最近添加</h2>
            <p class="sub">你最新收藏的书签</p>
          </div>
          <router-link to="/admin/links" class="panel-link">
            管理 <i class="fa-solid fa-arrow-right" />
          </router-link>
        </div>
        <div class="recent-list">
          <div v-for="item in overview?.recent_links || []" :key="item.id" class="recent-item">
            <FaviconImg :link="item" :size="28" />
            <div class="recent-info">
              <strong>{{ item.title }}</strong>
              <span>{{ item.category_name }} · {{ fromNow(item.created_at) }}</span>
            </div>
            <a :href="item.url" target="_blank" rel="noopener noreferrer" class="recent-open" title="打开链接">
              <i class="fa-solid fa-arrow-up-right-from-square" />
            </a>
          </div>
          <p v-if="!overview?.recent_links?.length" class="empty-text">还没有添加书签</p>
        </div>
      </section>
    </div>

    <section class="system-strip">
      <div class="system-item">
        <span class="system-icon"><i class="fa-solid fa-circle-nodes" /></span>
        <div>
          <span>系统版本</span>
          <strong>iNav v{{ overview?.system?.version || '1.0.0' }}</strong>
        </div>
      </div>
      <div class="system-item">
        <span class="system-icon green"><i class="fa-solid fa-database" /></span>
        <div>
          <span>数据库</span>
          <strong>{{ (overview?.system?.db_type || 'sqlite').toUpperCase() }}</strong>
        </div>
      </div>
      <div class="system-item">
        <span class="system-icon amber"><i class="fa-regular fa-clock" /></span>
        <div>
          <span>服务器时间</span>
          <strong>{{ formatDate(overview?.system?.server_time, true) }}</strong>
        </div>
      </div>
      <div class="system-links">
        <a href="/docs" target="_blank" rel="noopener"><i class="fa-solid fa-code" /> API 文档</a>
        <a href="/" target="_blank" rel="noopener"><i class="fa-solid fa-house" /> 前台首页</a>
        <button type="button" class="system-reset" :disabled="resetting" @click="resetStats">
          <i class="fa-solid fa-eraser" /> {{ resetting ? '清空中…' : '清空统计' }}
        </button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { ElMessage, ElMessageBox } from 'element-plus'
import { statsApi, errorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'
import FaviconImg from '@/components/FaviconImg.vue'
import { compactNumber, formatDate, fromNow } from '@/utils/format'

const auth = useAuthStore()
const overview = ref(null)
const loading = ref(true)
const resetting = ref(false)
const error = ref('')
const trendChartRef = ref(null)
const pieChartRef = ref(null)
let trendChart = null
let pieChart = null

const pieColors = ['#1E9FFF', '#34D399', '#F59E0B', '#F472B6', '#A78BFA', '#22D3EE', '#FB7185']

const todayText = computed(() => {
  const date = new Date()
  const weekdays = ['日', '一', '二', '三', '四', '五', '六']
  return `${date.getFullYear()} 年 ${date.getMonth() + 1} 月 ${date.getDate()} 日 星期${weekdays[date.getDay()]}`
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 12) return '早上好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const counts = computed(() => overview.value?.counts || {})

const statCards = computed(() => [
  {
    key: 'links',
    label: '书签总数',
    value: counts.value.links || 0,
    unit: '个',
    icon: 'fa-solid fa-bookmark',
    color: '#1E9FFF',
    bg: 'rgba(30, 159, 255, 0.12)',
    foot: `${counts.value.private_links || 0} 个私密书签`,
  },  {
    key: 'categories',
    label: '分类数量',
    value: counts.value.categories || 0,
    unit: '个',
    icon: 'fa-solid fa-layer-group',
    color: '#34D399',
    bg: 'rgba(52, 211, 153, 0.14)',
    foot: '支持两级分类结构',
  },
  {
    key: 'clicks',
    label: '累计点击',
    value: counts.value.clicks || 0,
    unit: '次',
    icon: 'fa-solid fa-arrow-pointer',
    color: '#F59E0B',
    bg: 'rgba(245, 158, 11, 0.14)',
    foot: `今日 ${compactNumber(counts.value.today_clicks || 0)} 次点击`,
  },
  {
    key: 'visits',
    label: '今日访问',
    value: counts.value.today_visits || 0,
    unit: '次',
    icon: 'fa-solid fa-chart-line',
    color: '#A78BFA',
    bg: 'rgba(167, 139, 250, 0.14)',
    foot: `累计访问 ${compactNumber(counts.value.visits || 0)} 次`,
  },
])

function renderCharts() {
  if (!overview.value) return
  const trend = overview.value.trend || []

  if (trendChartRef.value) {
    trendChart = trendChart || echarts.init(trendChartRef.value)
    trendChart.setOption(
      {
        color: ['#1E9FFF', '#34D399'],
        grid: { left: 8, right: 14, top: 20, bottom: 8, containLabel: true },
        tooltip: {
          trigger: 'axis',
          backgroundColor: 'rgba(15, 23, 42, 0.92)',
          borderWidth: 0,
          textStyle: { color: '#e2e8f0', fontSize: 11 },
          axisPointer: { type: 'line', lineStyle: { color: '#cbd5e1', type: 'dashed' } },
        },
        xAxis: {
          type: 'category',
          boundaryGap: false,
          data: trend.map((item) => item.label),
          axisLine: { lineStyle: { color: '#e8edf4' } },
          axisTick: { show: false },
          axisLabel: { color: '#94a3b8', fontSize: 11 },
        },
        yAxis: {
          type: 'value',
          splitLine: { lineStyle: { color: '#f1f5f9' } },
          axisLabel: { color: '#b0bccb', fontSize: 11 },
        },
        series: [
          {
            name: '访问',
            type: 'line',
            smooth: true,
            symbol: 'circle',
            symbolSize: 6,
            showSymbol: false,
            lineStyle: { width: 2.5 },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(30, 159, 255, 0.22)' },
                { offset: 1, color: 'rgba(30, 159, 255, 0)' },
              ]),
            },
            data: trend.map((item) => item.visits),
          },
          {
            name: '点击',
            type: 'line',
            smooth: true,
            symbol: 'circle',
            symbolSize: 6,
            showSymbol: false,
            lineStyle: { width: 2.5 },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(52, 211, 153, 0.2)' },
                { offset: 1, color: 'rgba(52, 211, 153, 0)' },
              ]),
            },
            data: trend.map((item) => item.clicks),
          },
        ],
      },
      true
    )
  }

  if (pieChartRef.value) {
    pieChart = pieChart || echarts.init(pieChartRef.value)
    const distribution = overview.value.distribution || []
    pieChart.setOption(
      {
        color: pieColors,
        tooltip: {
          trigger: 'item',
          backgroundColor: 'rgba(15, 23, 42, 0.92)',
          borderWidth: 0,
          textStyle: { color: '#e2e8f0', fontSize: 11 },
          formatter: '{b}<br/>{c} 个书签（{d}%）',
        },
        series: [
          {
            type: 'pie',
            radius: ['62%', '84%'],
            center: ['50%', '50%'],
            avoidLabelOverlap: true,
            itemStyle: { borderColor: '#fff', borderWidth: 3, borderRadius: 5 },
            label: { show: false },
            emphasis: {
              scale: true,
              scaleSize: 4,
              label: { show: false },
            },
            data: distribution.map((item) => ({ name: item.name, value: item.value })),
          },
        ],
        graphic: [
          {
            type: 'text',
            left: 'center',
            top: '42%',
            style: {
              text: compactNumber(counts.value.links || 0),
              fill: '#0f172a',
              fontSize: 24,
              fontWeight: 800,
              textAlign: 'center',
            },
          },
          {
            type: 'text',
            left: 'center',
            top: '57%',
            style: {
              text: '书签总数',
              fill: '#94a3b8',
              fontSize: 10,
              textAlign: 'center',
            },
          },
        ],
      },
      true
    )
  }
}

function handleResize() {
  trendChart?.resize()
  pieChart?.resize()
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const { data } = await statsApi.overview()
    overview.value = data
    await nextTick()
    renderCharts()
  } catch (err) {
    error.value = errorMessage(err, '加载概览失败')
    ElMessage.error(error.value)
  } finally {
    loading.value = false
  }
}

async function resetStats() {
  try {
    await ElMessageBox.confirm(
      '将清空所有访问 / 点击日志，并把每个书签的点击量归零。书签、分类和用户数据不会受影响。',
      '清空统计数据',
      { type: 'warning', confirmButtonText: '清空', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  resetting.value = true
  try {
    await statsApi.reset()
    ElMessage.success('统计数据已清空')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '清空失败'))
  } finally {
    resetting.value = false
  }
}

onMounted(() => {
  load()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  pieChart?.dispose()
  trendChart = null
  pieChart = null
})
</script>

<style scoped>
.dash-alert {
  margin-bottom: 16px;
  border-radius: 10px;
}
.head-actions {
  display: flex;
  gap: 8px;
}
.head-actions i {
  margin-right: 4px;
}
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 15px;
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border: 1px solid #e8edf4;
  border-radius: 17px;
  padding: 17px 18px 15px;
  box-shadow: 0 6px 18px rgba(15, 23, 42, 0.03);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 30px rgba(15, 23, 42, 0.07);
}
.stat-top {
  display: flex;
  align-items: center;
  gap: 8px;
}
.stat-icon {
  width: 32px;
  height: 32px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 13px;
}
.stat-label {
  flex: 1;
  font-size: 12px;
  color: #64748b;
  font-weight: 500;
}
.stat-value {
  margin-top: 12px;
  font-size: 30px;
  font-weight: 800;
  letter-spacing: -1px;
  line-height: 1;
  color: #0f172a;
  font-variant-numeric: tabular-nums;
}
.stat-value small {
  font-size: 11px;
  font-weight: 500;
  color: #94a3b8;
  margin-left: 4px;
  letter-spacing: 0;
}
.stat-foot {
  margin: 9px 0 0;
  font-size: 10.5px;
  color: #a3aebd;
}
.chart-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.65fr) minmax(300px, 0.85fr);
  gap: 15px;
  margin-bottom: 16px;
}
.chart-panel,
.distribution-panel {
  overflow: hidden;
}
.trend-legend {
  display: flex;
  gap: 12px;
  font-size: 11.5px;
  color: #64748b;
}
.trend-legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.legend-dot {
  width: 7px;
  height: 7px;
  border-radius: 2px;
}
.legend-dot.visits {
  background: #1e9fff;
}
.legend-dot.clicks {
  background: #34d399;
}
.trend-chart {
  height: 264px;
}
.pie-chart {
  height: 178px;
}
.distribution-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 14px;
  margin-top: 8px;
}
.distribution-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
}
.dist-color {
  width: 7px;
  height: 7px;
  border-radius: 2px;
  flex: none;
}
.dist-name {
  flex: 1;
  color: #64748b;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dist-value {
  color: #334155;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.bottom-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr);
  gap: 15px;
  margin-bottom: 16px;
}
.panel-link {
  font-size: 11px;
  color: var(--accent);
  white-space: nowrap;
}
.panel-link i {
  font-size: 8px;
  margin-left: 2px;
}
.top-list,
.recent-list {
  padding: 8px 10px 12px;
  display: flex;
  flex-direction: column;
}
.top-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  transition: background 0.16s ease;
}
.top-item:hover {
  background: #f6f9fd;
}
.rank {
  width: 18px;
  font-size: 10.5px;
  font-weight: 700;
  color: #c2ccd9;
  text-align: center;
  flex: none;
}
.rank.top3 {
  color: var(--accent);
}
.top-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}
.top-info strong {
  font-size: 12px;
  color: #334155;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.top-info em {
  font-style: normal;
  font-size: 9.5px;
  color: #a3aebd;
}
.click-badge {
  font-size: 10px;
  color: #94a3b8;
  background: #f4f7fb;
  border-radius: 99px;
  padding: 2px 8px;
  flex: none;
}
.click-badge i {
  font-size: 8px;
  margin-right: 2px;
}
.recent-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  transition: background 0.16s ease;
}
.recent-item:hover {
  background: #f6f9fd;
}
.recent-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}
.recent-info strong {
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.recent-info span {
  font-size: 9.5px;
  color: #a3aebd;
}
.recent-open {
  width: 26px;
  height: 26px;
  display: grid;
  place-items: center;
  border-radius: 7px;
  color: #b0bccb;
  background: #f6f9fd;
  font-size: 9px;
}
.recent-open:hover {
  color: #fff;
  background: var(--accent);
}
.empty-text {
  padding: 26px 10px;
  text-align: center;
  color: #b6c2d1;
  font-size: 12px;
}
.system-strip {
  display: flex;
  align-items: center;
  gap: 26px;
  flex-wrap: wrap;
  padding: 14px 20px;
  border-radius: 15px;
  background: #fff;
  border: 1px solid #e8edf4;
}
.system-item {
  display: flex;
  align-items: center;
  gap: 9px;
}
.system-icon {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: #e0f2fe;
  color: #0284c7;
  font-size: 11px;
}
.system-icon.green {
  background: #d1fae5;
  color: #059669;
}
.system-icon.amber {
  background: #fef3c7;
  color: #d97706;
}
.system-item div {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}
.system-item span {
  font-size: 9.5px;
  color: #a3aebd;
}
.system-item strong {
  font-size: 11.5px;
  color: #475467;
}
.system-links {
  margin-left: auto;
  display: flex;
  gap: 16px;
  font-size: 11px;
}
.system-links a {
  color: #94a3b8;
}
.system-links a:hover {
  color: var(--accent);
}
.system-links i {
  margin-right: 4px;
}
.system-reset {
  appearance: none;
  border: 0;
  background: transparent;
  padding: 0;
  font-family: inherit;
  font-size: 11px;
  color: #b0bccb;
  cursor: pointer;
}
.system-reset:hover {
  color: #dc2626;
}
.system-reset:disabled {
  opacity: 0.55;
  cursor: wait;
}
@media (max-width: 1100px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .chart-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .distribution-panel .panel-body {
    display: grid;
    grid-template-columns: 220px 1fr;
    align-items: center;
    gap: 18px;
  }
  .distribution-list {
    margin-top: 0;
  }
}
@media (max-width: 620px) {
  .distribution-panel .panel-body {
    display: block;
  }
  .distribution-list {
    margin-top: 8px;
  }
}
@media (max-width: 1000px) {
  .bottom-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 620px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }
  .stat-card {
    padding: 14px 14px 12px;
  }
  .stat-value {
    font-size: 25px;
  }
  .stat-foot {
    font-size: 9.5px;
  }
  .distribution-panel .panel-body {
    grid-template-columns: 1fr;
  }
  .system-strip {
    gap: 16px;
  }
  .system-links {
    margin-left: 0;
    width: 100%;
  }
}
@media (max-width: 380px) {
  .stat-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
