<template>
  <el-dialog
    v-model="visible"
    title="AI 智能归类"
    width="920px"
    :close-on-click-modal="false"
    destroy-on-close
    class="ai-dialog"
    @closed="onClosed"
  >
    <div v-if="!statusLoading && !status.configured" class="config-hint">
      <div class="hint-icon"><i class="fa-solid fa-wand-magic-sparkles" /></div>
      <div class="hint-body">
        <strong>AI 功能尚未启用</strong>
        <p>{{ status.message || '请在 config.yaml 中配置 ai 段后重启服务' }}</p>
        <p class="hint-code">
          在 <code>config.yaml</code> 中设置：<br />
          <code>ai.enabled: true</code>、<code>ai.api_key: 你的 Key</code>、
          <code>ai.base_url</code>、<code>ai.model</code>
        </p>
      </div>
    </div>

    <template v-else>
      <div class="scope-row">
        <div class="scope-info">
          <span class="scope-label">整理范围</span>
          <el-radio-group v-model="scope" size="small" :disabled="running">
            <el-radio-button value="selected" :disabled="!selectedIds.length">
              选中的 {{ selectedIds.length }} 条
            </el-radio-button>
            <el-radio-button value="filtered">
              当前筛选的 {{ filterTotal }} 条
            </el-radio-button>
          </el-radio-group>
        </div>
        <div class="scope-actions">
          <el-button round :loading="running" :disabled="!canRun" @click="run">
            <i class="fa-solid fa-wand-magic-sparkles" /> 开始分析
          </el-button>
        </div>
      </div>

      <p class="privacy-note">
        <i class="fa-solid fa-shield-halved" />
        只发送标题、网址和描述给 AI，结果仅作为建议，确认后才会写入；
        <template v-if="status.send_private_links">私密书签也会参与。</template>
        <template v-else>私密书签默认跳过。</template>
        模型：{{ status.model || '—' }}
      </p>

      <div v-if="running" class="progress-box">
        <div class="progress-head">
          <span>
            <i class="fa-solid fa-circle-notch fa-spin" />
            正在分析第 {{ progressCurrent }} / {{ progressTotal }} 批…
          </span>
          <span class="progress-pct">{{ progressPercent }}%</span>
        </div>
        <el-progress :percentage="progressPercent" :show-text="false" :stroke-width="6" />
        <p class="progress-tip">书签较多时需要一点时间，请勿关闭窗口。</p>
      </div>

      <el-alert
        v-if="error"
        :title="error"
        type="error"
        show-icon
        :closable="false"
        class="ai-alert"
      />

      <div v-if="suggestions.length" class="result-block">
        <div class="result-head">
          <span class="result-title">
            <i class="fa-solid fa-lightbulb" />
            获得 {{ suggestions.length }} 条建议，其中 {{ changedCount }} 条需要调整
          </span>
          <div class="result-tools">
            <el-checkbox
              v-model="onlyChanged"
              size="small"
              @change="syncSelection"
            >
              只看需要调整的
            </el-checkbox>
            <el-checkbox
              v-model="onlyConfident"
              size="small"
              @change="syncSelection"
            >
              仅置信度 ≥ 0.6
            </el-checkbox>
          </div>
        </div>

        <el-table
          ref="tableRef"
          :data="displaySuggestions"
          row-key="link_id"
          max-height="380"
          size="small"
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="42" />
          <el-table-column label="书签" min-width="220">
            <template #default="{ row }">
              <div class="ai-link-cell">
                <FaviconImg :link="row" :size="24" />
                <div class="ai-link-text">
                  <strong>{{ row.title }}</strong>
                  <span>{{ hostOf(row.url) }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="当前分类" width="130">
            <template #default="{ row }">
              <span class="cat-chip current">{{ row.current_category_name || '未分类' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="建议分类" width="130">
            <template #default="{ row }">
              <span class="cat-chip suggested">{{ row.category_name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="置信度" width="110">
            <template #default="{ row }">
              <div class="confidence">
                <span class="confidence-bar">
                  <i
                    :style="{ width: `${Math.round(row.confidence * 100)}%` }"
                    :class="confidenceClass(row.confidence)"
                  />
                </span>
                <em>{{ Math.round(row.confidence * 100) }}%</em>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="理由" min-width="160">
            <template #default="{ row }">
              <span class="ai-reason">{{ row.reason || '—' }}</span>
            </template>
          </el-table-column>
        </el-table>

        <div v-if="skipped.length" class="skipped-note">
          <i class="fa-solid fa-circle-info" />
          跳过 {{ skipped.length }} 条：{{ skipped[0].reason }}
        </div>
      </div>

      <div v-else-if="finished && !error" class="empty-result">
        <i class="fa-regular fa-face-smile" />
        <p>没有需要调整的书签，分类已经整理得不错了。</p>
      </div>
    </template>

    <template #footer>
      <div class="ai-footer">
        <span class="footer-hint">
          <template v-if="selectedSuggestions.length">
            已选择 {{ selectedSuggestions.length }} 条建议
          </template>
          <template v-else>应用后会把这些书签移动到建议的分类</template>
        </span>
        <div class="footer-actions">
          <el-button round @click="visible = false">关闭</el-button>
          <el-button
            type="primary"
            round
            :loading="applying"
            :disabled="!selectedSuggestions.length"
            @click="apply"
          >
            应用 {{ selectedSuggestions.length }} 条建议
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import FaviconImg from '@/components/FaviconImg.vue'
import { aiApi, linkApi, errorMessage } from '@/api'
import { hostOf } from '@/utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  selectedIds: { type: Array, default: () => [] },
  filter: { type: Object, default: () => ({}) },
  filterTotal: { type: Number, default: 0 },
})

const emit = defineEmits(['update:modelValue', 'applied'])

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})

const status = ref({ configured: false, message: '', model: '', send_private_links: false })
const statusLoading = ref(true)
const scope = ref('selected')
const running = ref(false)
const applying = ref(false)
const finished = ref(false)
const error = ref('')
const suggestions = ref([])
const skipped = ref([])
const selectedSuggestions = ref([])
const onlyChanged = ref(true)
const onlyConfident = ref(false)
const tableRef = ref(null)

const progressCurrent = ref(0)
const progressTotal = ref(0)
const progressPercent = ref(0)

const canRun = computed(() =>
  scope.value === 'selected' ? props.selectedIds.length > 0 : props.filterTotal > 0
)

const changedCount = computed(() => suggestions.value.filter((item) => item.changed).length)

const displaySuggestions = computed(() =>
  suggestions.value.filter((item) => {
    if (onlyChanged.value && !item.changed) return false
    if (onlyConfident.value && item.confidence < 0.6) return false
    return true
  })
)

function confidenceClass(value) {
  if (value >= 0.75) return 'high'
  if (value >= 0.5) return 'mid'
  return 'low'
}

function onSelectionChange(rows) {
  selectedSuggestions.value = rows
}

function syncSelection() {
  nextTick(() => {
    const table = tableRef.value
    if (!table) return
    table.clearSelection()
    const changedOnly = displaySuggestions.value.filter(
      (item) => !onlyConfident.value || item.confidence >= 0.6
    )
    changedOnly.forEach((item) => table.toggleRowSelection(item, true))
  })
}

async function loadStatus() {
  statusLoading.value = true
  try {
    const { data } = await aiApi.status()
    status.value = data
    if (!props.selectedIds.length && props.filterTotal > 0) scope.value = 'filtered'
  } catch (err) {
    status.value = { configured: false, message: errorMessage(err, '无法读取 AI 配置') }
  } finally {
    statusLoading.value = false
  }
}

async function run() {
  if (running.value || !canRun.value) return
  running.value = true
  finished.value = false
  error.value = ''
  suggestions.value = []
  skipped.value = []
  selectedSuggestions.value = []
  progressCurrent.value = 0
  progressPercent.value = 0

  const params =
    scope.value === 'selected'
      ? { link_ids: props.selectedIds }
      : {
          q: props.filter.q || '',
          category_id: props.filter.category_id || null,
          visibility: props.filter.visibility || '',
        }

  const limit = scope.value === 'selected' ? props.selectedIds.length : Math.max(1, props.filterTotal)
  const batch = 25
  progressTotal.value = Math.max(1, Math.ceil(limit / batch))

  try {
    for (let offset = 0; offset < limit; offset += batch) {
      const slice =
        scope.value === 'selected'
          ? params.link_ids.slice(offset, offset + batch)
          : undefined
      const payload =
        scope.value === 'selected'
          ? { link_ids: slice }
          : { ...params, limit: Math.min(batch, limit - offset) }

      // Filtered mode needs paging: ask for the first N each round via offset
      if (scope.value === 'filtered') {
        payload.offset = offset
      }

      const { data } = await aiApi.suggest(payload)
      suggestions.value = suggestions.value.concat(data.suggestions || [])
      skipped.value = skipped.value.concat(data.skipped || [])
      progressCurrent.value = Math.min(progressTotal.value, progressCurrent.value + 1)
      progressPercent.value = Math.round((progressCurrent.value / progressTotal.value) * 100)
    }
    finished.value = true
    syncSelection()
    if (suggestions.value.length) {
      ElMessage.success(`AI 返回 ${suggestions.value.length} 条归类建议`)
    }
  } catch (err) {
    error.value = errorMessage(err, 'AI 分析失败')
  } finally {
    running.value = false
  }
}

async function apply() {
  if (!selectedSuggestions.value.length) return
  applying.value = true
  try {
    const groups = new Map()
    for (const item of selectedSuggestions.value) {
      const list = groups.get(item.category_id) || []
      list.push(item.link_id)
      groups.set(item.category_id, list)
    }
    let affected = 0
    for (const [categoryId, ids] of groups) {
      const { data } = await linkApi.batch({
        action: 'move',
        ids,
        category_id: categoryId,
      })
      affected += data.affected || 0
    }
    ElMessage.success(`已移动 ${affected} 个书签到建议分类`)
    emit('applied')
    visible.value = false
  } catch (err) {
    ElMessage.error(errorMessage(err, '应用失败'))
  } finally {
    applying.value = false
  }
}

function onClosed() {
  suggestions.value = []
  skipped.value = []
  selectedSuggestions.value = []
  error.value = ''
  finished.value = false
  progressPercent.value = 0
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) loadStatus()
  }
)
</script>

<style scoped>
.config-hint {
  display: flex;
  gap: 14px;
  padding: 20px;
  border-radius: 14px;
  background: #f8fafc;
  border: 1px dashed #dbe4ef;
}
.hint-icon {
  width: 42px;
  height: 42px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 17px;
  flex: none;
}
.hint-body strong {
  display: block;
  font-size: 13px;
  color: #1e293b;
  margin-bottom: 5px;
}
.hint-body p {
  margin: 0 0 6px;
  font-size: 11.5px;
  line-height: 1.7;
  color: #64748b;
}
.hint-code {
  font-size: 11px !important;
  color: #94a3b8 !important;
}
.hint-code code {
  background: #eef2f7;
  border-radius: 4px;
  padding: 1px 5px;
  color: #475467;
}
.scope-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.scope-info {
  display: flex;
  align-items: center;
  gap: 10px;
}
.scope-label {
  font-size: 11.5px;
  font-weight: 600;
  color: #475467;
}
.privacy-note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin: 12px 0 0;
  font-size: 10.5px;
  line-height: 1.7;
  color: #a3aebd;
}
.privacy-note i {
  color: #cbd5e1;
  margin-top: 3px;
}
.progress-box {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: 12px;
  background: #f0f9ff;
  border: 1px solid #e0f2fe;
}
.progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 11.5px;
  color: #0369a1;
}
.progress-pct {
  font-weight: 700;
}
.progress-tip {
  margin: 8px 0 0;
  font-size: 10px;
  color: #7ba7bd;
}
.ai-alert {
  margin-top: 14px;
  border-radius: 10px;
}
.result-block {
  margin-top: 16px;
}
.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.result-title {
  font-size: 12px;
  color: #475467;
}
.result-title i {
  color: #f59e0b;
  margin-right: 4px;
}
.result-tools {
  display: flex;
  gap: 14px;
}
.ai-link-cell {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.ai-link-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.35;
}
.ai-link-text strong {
  font-size: 12px;
  color: #1e293b;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ai-link-text span {
  font-size: 9.5px;
  color: #a3aebd;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.cat-chip {
  display: inline-block;
  max-width: 110px;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 10.5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.cat-chip.current {
  background: #f1f5f9;
  color: #64748b;
}
.cat-chip.suggested {
  background: var(--accent-soft);
  color: color-mix(in srgb, var(--accent), #0b4a7a 28%);
  font-weight: 600;
}
.confidence {
  display: flex;
  align-items: center;
  gap: 6px;
}
.confidence-bar {
  flex: 1;
  height: 4px;
  border-radius: 99px;
  background: #eef2f7;
  overflow: hidden;
  min-width: 40px;
}
.confidence-bar i {
  display: block;
  height: 100%;
  border-radius: 99px;
}
.confidence-bar i.high {
  background: #10b981;
}
.confidence-bar i.mid {
  background: #f59e0b;
}
.confidence-bar i.low {
  background: #94a3b8;
}
.confidence em {
  font-style: normal;
  font-size: 9.5px;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}
.ai-reason {
  font-size: 10.5px;
  color: #94a3b8;
  line-height: 1.5;
}
.skipped-note {
  margin-top: 10px;
  font-size: 10.5px;
  color: #b45309;
}
.skipped-note i {
  margin-right: 4px;
}
.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 34px 0 20px;
  color: #b6c2d1;
  font-size: 12px;
}
.empty-result i {
  font-size: 26px;
}
.ai-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.footer-hint {
  font-size: 10.5px;
  color: #a3aebd;
}
.footer-actions {
  display: flex;
  gap: 8px;
}
.footer-actions i {
  margin-right: 4px;
}
@media (max-width: 760px) {
  .ai-footer {
    flex-direction: column;
    align-items: stretch;
  }
  .footer-actions {
    justify-content: flex-end;
  }
  .scope-row {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
