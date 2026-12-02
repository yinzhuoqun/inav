<template>
  <div class="page links-page">
    <div class="page-head">
      <div>
        <h1>链接管理</h1>
        <p>管理所有书签，支持批量移动、隐私设置与权重排序</p>
      </div>
      <div class="head-actions">
        <el-button :loading="loading" plain round @click="load">
          <i class="fa-solid fa-rotate" /> 刷新
        </el-button>
        <el-button type="primary" round @click="openCreate">
          <i class="fa-solid fa-plus" /> 添加链接
        </el-button>
      </div>
    </div>

    <section class="panel filter-panel">
      <div class="filter-row">
        <el-input
          v-model="filters.q"
          class="search-input"
          placeholder="搜索标题、网址或描述"
          clearable
          @keyup.enter="applyFilters"
          @clear="applyFilters"
        >
          <template #prefix><i class="fa-solid fa-magnifying-glass" /></template>
        </el-input>

        <el-select v-model="filters.category_id" placeholder="全部分类" clearable class="filter-select category-filter" @change="applyFilters">
          <el-option v-for="option in flatCategories" :key="option.id" :label="option.label" :value="option.id" />
        </el-select>

        <el-select v-model="filters.visibility" placeholder="全部可见性" clearable class="filter-select small" @change="applyFilters">
          <el-option label="公开" value="public" />
          <el-option label="私密" value="private" />
        </el-select>

        <el-select v-model="filters.sort" class="filter-select small" @change="applyFilters">
          <el-option label="按权重排序" value="weight" />
          <el-option label="按创建时间" value="created" />
          <el-option label="按点击量" value="clicks" />
          <el-option label="按标题" value="title" />
        </el-select>

        <div class="filter-actions">
          <el-button type="primary" plain round @click="applyFilters">筛选</el-button>
          <el-button v-if="hasFilters" text round @click="resetFilters">重置</el-button>
        </div>
      </div>
    </section>

    <div v-if="selection.length" class="batch-bar">
      <span class="batch-count">
        <i class="fa-solid fa-square-check" />
        已选择 <strong>{{ selection.length }}</strong> 个链接
      </span>
      <div class="batch-actions">
        <el-button size="small" round @click="aiDialogVisible = true">
          <i class="fa-solid fa-wand-magic-sparkles" /> AI 归类
        </el-button>
        <el-button size="small" round @click="batchMoveVisible = true">
          <i class="fa-solid fa-folder-tree" /> 移动到
        </el-button>
        <el-button size="small" round @click="batchAction('private')">
          <i class="fa-solid fa-lock" /> 设为私密
        </el-button>
        <el-button size="small" round @click="batchAction('public')">
          <i class="fa-solid fa-globe" /> 设为公开
        </el-button>
        <el-button size="small" round @click="batchAction('top')">
          <i class="fa-solid fa-thumbtack" /> 置顶
        </el-button>
        <el-button size="small" round @click="batchAction('untop')">
          <i class="fa-solid fa-thumbtack" /> 取消置顶
        </el-button>
        <el-button size="small" type="danger" plain round @click="batchDelete">
          <i class="fa-solid fa-trash-can" /> 删除
        </el-button>
      </div>
    </div>

    <section class="panel table-panel">
      <div class="panel-head">
        <div>
          <h2>全部链接</h2>
          <p class="sub">共 {{ total }} 个书签<template v-if="hasFilters">（已筛选）</template></p>
        </div>
        <div class="head-tools">
          <el-button size="small" round class="ai-entry" @click="aiDialogVisible = true">
            <i class="fa-solid fa-wand-magic-sparkles" /> AI 智能归类
          </el-button>
          <router-link to="/admin/transfer" class="panel-link">
            <i class="fa-solid fa-file-import" /> 批量导入
          </router-link>
        </div>
      </div>

      <el-table
        ref="tableRef"
        v-loading="loading"
        :data="items"
        row-key="id"
        class="links-table"
        @selection-change="onSelectionChange"
      >
        <el-table-column v-if="showSelection" type="selection" width="46" />
        <el-table-column label="书签" :min-width="titleMinWidth">
          <template #default="{ row }">
            <div class="link-cell">
              <FaviconImg :link="row" :size="34" />
              <div class="link-info">
                <div class="link-title">
                  <span>{{ row.title }}</span>
                  <i v-if="row.is_top" class="fa-solid fa-thumbtack top-icon" title="置顶" />
                  <i v-if="row.is_private" class="fa-solid fa-lock private-icon" title="私密" />
                </div>
                <a :href="row.url" target="_blank" rel="noopener noreferrer" class="link-url">
                  {{ hostOf(row.url) }}
                  <i class="fa-solid fa-arrow-up-right-from-square" />
                </a>
                <div v-if="compactMeta" class="link-mobile-meta">
                  <span class="mini-cat">{{ row.category_name }}</span>
                  <span><i class="fa-solid fa-arrow-pointer" /> {{ row.clicks }}</span>
                  <span :class="{ private: row.is_private }">
                    <i :class="row.is_private ? 'fa-solid fa-lock' : 'fa-solid fa-globe'" />
                    {{ row.is_private ? '私密' : '公开' }}
                  </span>
                  <span>权重 {{ row.weight }}</span>
                </div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column v-if="showCategory" label="分类" width="140">
          <template #default="{ row }">
            <span class="category-pill">{{ row.category_name }}</span>
          </template>
        </el-table-column>
        <el-table-column v-if="showWeight" label="权重" width="80" align="center">
          <template #default="{ row }">
            <span class="weight">{{ row.weight }}</span>
          </template>
        </el-table-column>
        <el-table-column v-if="showClicks" label="点击" width="90" align="center">
          <template #default="{ row }">
            <span class="clicks"><i class="fa-solid fa-arrow-pointer" /> {{ row.clicks }}</span>
          </template>
        </el-table-column>
        <el-table-column v-if="showVisibility" label="可见性" width="100">
          <template #default="{ row }">
            <span class="visibility" :class="{ private: row.is_private }">
              <i :class="row.is_private ? 'fa-solid fa-lock' : 'fa-solid fa-globe'" />
              {{ row.is_private ? '私密' : '公开' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column v-if="showUpdated" label="更新时间" width="130">
          <template #default="{ row }">
            <span class="date-text">{{ formatDate(row.updated_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right" align="right">
          <template #default="{ row }">
            <el-tooltip content="打开链接" placement="top">
              <el-button link @click="openLink(row)"><i class="fa-solid fa-arrow-up-right-from-square" /></el-button>
            </el-tooltip>
            <el-tooltip content="编辑" placement="top">
              <el-button link type="primary" @click="openEdit(row)"><i class="fa-solid fa-pen" /></el-button>
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button link type="danger" @click="removeLink(row)"><i class="fa-solid fa-trash-can" /></el-button>
            </el-tooltip>
          </template>
        </el-table-column>
        <template #empty>
          <div class="table-empty">
            <i class="fa-regular fa-bookmark" />
            <p>{{ hasFilters ? '没有符合条件的链接' : '还没有书签，添加第一个吧' }}</p>
            <el-button type="primary" round size="small" @click="hasFilters ? resetFilters() : openCreate()">
              {{ hasFilters ? '重置筛选' : '添加链接' }}
            </el-button>
          </div>
        </template>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="filters.page"
          v-model:page-size="filters.page_size"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handlePageSizeChange"
          @current-change="load"
        />
      </div>
    </section>

    <el-drawer
      v-model="drawerVisible"
      :title="editing ? '编辑链接' : '添加链接'"
      :size="drawerSize"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-hint">
          <i class="fa-solid fa-wand-magic-sparkles" />
          粘贴网址后点击「智能识别」，可自动获取标题、描述与图标。
        </div>

        <el-form-item label="链接地址" prop="url">
          <div class="url-row">
            <el-input v-model="form.url" placeholder="https://example.com" clearable />
            <el-button round :loading="fetching" :disabled="!form.url" @click="recognize">
              <i class="fa-solid fa-wand-magic-sparkles" /> 识别
            </el-button>
          </div>
        </el-form-item>

        <div class="preview-card">
          <FaviconImg :link="{ ...form, title: form.title || form.url }" :size="38" />
          <div class="preview-info">
            <strong>{{ form.title || '链接标题预览' }}</strong>
            <span>{{ form.description || hostOf(form.url) || '链接描述会显示在这里' }}</span>
          </div>
          <span v-if="form.is_private" class="preview-badge"><i class="fa-solid fa-lock" /> 私密</span>
        </div>

        <div class="form-grid">
          <el-form-item label="标题" prop="title">
            <el-input v-model="form.title" placeholder="例如：GitHub" maxlength="120" />
          </el-form-item>
          <el-form-item label="所属分类" prop="category_id">
            <div class="category-row">
              <el-select v-model="form.category_id" placeholder="请选择分类" filterable style="width: 100%">
                <el-option v-for="option in flatCategories" :key="option.id" :label="option.label" :value="option.id" />
              </el-select>
              <el-tooltip content="让 AI 根据标题和网址推荐分类" placement="top">
                <el-button
                  round
                  class="ai-pick-btn"
                  :loading="aiPicking"
                  :disabled="!form.url"
                  @click="pickCategoryWithAi"
                >
                  <i class="fa-solid fa-wand-magic-sparkles" />
                </el-button>
              </el-tooltip>
            </div>
          </el-form-item>
        </div>

        <div class="form-grid">
          <el-form-item label="权重">
            <el-input-number v-model="form.weight" :min="0" :max="9999" controls-position="right" style="width: 100%" />
            <p class="field-tip">数值越大越靠前，置顶始终优先</p>
          </el-form-item>
          <el-form-item label="图标地址">
            <el-input v-model="form.icon" placeholder="留空自动获取网站图标" />
          </el-form-item>
        </div>

        <el-form-item label="备用地址">
          <el-input v-model="form.standby_url" placeholder="可选，主地址无法访问时使用" />
        </el-form-item>

        <el-form-item label="描述">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            maxlength="240"
            show-word-limit
            placeholder="简单描述这个网站，会展示在卡片上"
          />
        </el-form-item>

        <div class="switch-grid">
          <div class="switch-item">
            <div>
              <strong>私密链接</strong>
              <span>开启后仅登录管理员可见</span>
            </div>
            <el-switch v-model="form.is_private" />
          </div>
          <div class="switch-item">
            <div>
              <strong>置顶显示</strong>
              <span>在分类中优先展示</span>
            </div>
            <el-switch v-model="form.is_top" />
          </div>
        </div>
      </el-form>

      <template #footer>
        <div class="drawer-footer">
          <el-button round @click="drawerVisible = false">取消</el-button>
          <el-button type="primary" round :loading="saving" @click="save">
            {{ editing ? '保存修改' : '添加链接' }}
          </el-button>
        </div>
      </template>
    </el-drawer>

    <el-dialog v-model="batchMoveVisible" title="批量移动到分类" width="440px">
      <el-select v-model="batchTarget" placeholder="请选择目标分类" filterable style="width: 100%">
        <el-option v-for="option in flatCategories" :key="option.id" :label="option.label" :value="option.id" />
      </el-select>
      <template #footer>
        <el-button round @click="batchMoveVisible = false">取消</el-button>
        <el-button type="primary" round :disabled="!batchTarget" :loading="batching" @click="confirmBatchMove">
          移动 {{ selection.length }} 个链接
        </el-button>
      </template>
    </el-dialog>

    <AiCategorizeDialog
      v-model="aiDialogVisible"
      :selected-ids="selectedIds"
      :filter="filters"
      :filter-total="total"
      @applied="load"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import FaviconImg from '@/components/FaviconImg.vue'
import AiCategorizeDialog from '@/components/AiCategorizeDialog.vue'
import { categoryApi, linkApi, aiApi, errorMessage } from '@/api'
import { formatDate, hostOf } from '@/utils/format'
import { useViewport } from '@/composables/useViewport'

const route = useRoute()
const router = useRouter()
const viewportWidth = useViewport()
const tableRef = ref(null)
const formRef = ref(null)
const items = ref([])
const categories = ref([])
const total = ref(0)
const loading = ref(true)
const saving = ref(false)
const fetching = ref(false)
const batching = ref(false)
const drawerVisible = ref(false)
const batchMoveVisible = ref(false)
const aiDialogVisible = ref(false)
const aiPicking = ref(false)
const batchTarget = ref(null)
const editing = ref(null)
const selection = ref([])
const drawerSize = ref(window.innerWidth < 700 ? '100%' : '580px')

const filters = reactive({
  q: '',
  category_id: null,
  visibility: '',
  sort: 'weight',
  page: 1,
  page_size: 10,
})

const form = reactive({
  title: '',
  url: '',
  standby_url: '',
  icon: '',
  description: '',
  category_id: null,
  weight: 0,
  is_private: false,
  is_top: false,
})

const rules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  url: [
    { required: true, message: '请输入链接地址', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (!value) {
          callback()
          return
        }
        try {
          const parsed = new URL(value)
          if (!['http:', 'https:'].includes(parsed.protocol) || !parsed.hostname) {
            callback(new Error('请输入有效的 http(s) 链接'))
          } else {
            callback()
          }
        } catch {
          callback(new Error('请输入有效的 http(s) 链接'))
        }
      },
      trigger: 'blur',
    },
  ],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
}

const hasFilters = computed(
  () => Boolean(filters.q || filters.category_id || filters.visibility || filters.sort !== 'weight')
)

const flatCategories = computed(() => {
  const result = []
  const roots = categories.value.filter((item) => !item.parent_id)
  for (const root of roots) {
    result.push({ id: root.id, label: root.name })
    for (const child of categories.value.filter((item) => item.parent_id === root.id)) {
      result.push({ id: child.id, label: `　└ ${child.name}` })
    }
  }
  return result
})

const selectedIds = computed(() => selection.value.map((row) => row.id))

const showSelection = computed(() => viewportWidth.value > 620)
const showCategory = computed(() => viewportWidth.value > 700)
const showWeight = computed(() => viewportWidth.value > 1100)
const showClicks = computed(() => viewportWidth.value > 840)
const showVisibility = computed(() => viewportWidth.value > 1100)
const showUpdated = computed(() => viewportWidth.value > 1350)
const compactMeta = computed(() => viewportWidth.value <= 700)
const titleMinWidth = computed(() => (viewportWidth.value <= 620 ? 200 : 300))

function resetForm() {
  Object.assign(form, {
    title: '',
    url: '',
    standby_url: '',
    icon: '',
    description: '',
    category_id: filters.category_id || flatCategories.value[0]?.id || null,
    weight: 0,
    is_private: false,
    is_top: false,
  })
}

async function loadCategories() {
  try {
    const { data } = await categoryApi.list()
    categories.value = data.items || []
  } catch (err) {
    ElMessage.error(errorMessage(err, '加载分类失败'))
  }
}

async function load() {
  loading.value = true
  try {
    const params = {
      page: filters.page,
      page_size: filters.page_size,
      sort: filters.sort,
    }
    if (filters.q.trim()) params.q = filters.q.trim()
    if (filters.category_id) params.category_id = filters.category_id
    if (filters.visibility) params.visibility = filters.visibility
    const { data } = await linkApi.list(params)
    items.value = data.items || []
    total.value = data.total || 0
  } catch (err) {
    ElMessage.error(errorMessage(err, '加载链接失败'))
  } finally {
    loading.value = false
  }
}

function applyFilters() {
  filters.page = 1
  load()
}

function resetFilters() {
  filters.q = ''
  filters.category_id = null
  filters.visibility = ''
  filters.sort = 'weight'
  filters.page = 1
  load()
}

function handlePageSizeChange() {
  filters.page = 1
  load()
}

function onSelectionChange(rows) {
  selection.value = rows
}

function openCreate() {
  editing.value = null
  resetForm()
  drawerVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    title: row.title,
    url: row.url,
    standby_url: row.standby_url || '',
    icon: row.icon || '',
    description: row.description || '',
    category_id: row.category_id,
    weight: row.weight || 0,
    is_private: Boolean(row.is_private),
    is_top: Boolean(row.is_top),
  })
  drawerVisible.value = true
}

function openLink(row) {
  window.open(row.url, '_blank', 'noopener,noreferrer')
}

async function recognize() {
  if (!form.url || !/^https?:\/\//i.test(form.url)) {
    ElMessage.warning('请先填写有效的 http(s) 链接')
    return
  }
  fetching.value = true
  try {
    const { data } = await linkApi.fetchMeta(form.url)
    if (data.title) form.title = data.title
    if (data.description) form.description = data.description
    if (data.icon) form.icon = data.icon
    ElMessage.success('已获取网站信息')
  } catch (err) {
    ElMessage.error(errorMessage(err, '识别失败，请手动填写'))
  } finally {
    fetching.value = false
  }
}

async function pickCategoryWithAi() {
  if (aiPicking.value) return
  if (!form.url || !/^https?:\/\//i.test(form.url)) {
    ElMessage.warning('请先填写有效的 http(s) 链接')
    return
  }
  aiPicking.value = true
  try {
    const { data } = await aiApi.suggestForLink({
      title: form.title || '',
      url: form.url,
      description: form.description || '',
    })
    form.category_id = data.category_id
    const percent = Math.round((data.confidence || 0) * 100)
    ElMessage.success(
      `已推荐分类「${data.category_name}」（置信度 ${percent}%）` +
        (data.reason ? `：${data.reason}` : '')
    )
  } catch (err) {
    ElMessage.error(errorMessage(err, 'AI 推荐失败'))
  } finally {
    aiPicking.value = false
  }
}

async function save() {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    const payload = {
      title: form.title.trim(),
      url: form.url.trim(),
      standby_url: form.standby_url.trim(),
      icon: form.icon.trim(),
      description: form.description,
      category_id: form.category_id,
      weight: form.weight,
      is_private: form.is_private,
      is_top: form.is_top,
    }
    if (editing.value) {
      await linkApi.update(editing.value.id, payload)
      ElMessage.success('链接已更新')
    } else {
      await linkApi.create(payload)
      ElMessage.success('链接已添加')
    }
    drawerVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function removeLink(row) {
  try {
    await ElMessageBox.confirm(`确定删除「${row.title}」吗？该操作不可撤销。`, '删除链接', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await linkApi.remove(row.id)
    ElMessage.success('链接已删除')
    if (items.value.length === 1 && filters.page > 1) filters.page -= 1
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '删除失败'))
  }
}

async function batchAction(action) {
  if (!selectedIds.value.length) return
  batching.value = true
  try {
    const { data } = await linkApi.batch({ action, ids: selectedIds.value })
    ElMessage.success(`已处理 ${data.affected} 个链接`)
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '批量操作失败'))
  } finally {
    batching.value = false
  }
}

async function batchDelete() {
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${selection.value.length} 个链接吗？该操作不可撤销。`,
      '批量删除',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  batchAction('delete')
}

async function confirmBatchMove() {
  if (!batchTarget.value) return
  batching.value = true
  try {
    const { data } = await linkApi.batch({
      action: 'move',
      ids: selectedIds.value,
      category_id: batchTarget.value,
    })
    ElMessage.success(`已移动 ${data.affected} 个链接`)
    batchMoveVisible.value = false
    batchTarget.value = null
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '移动失败'))
  } finally {
    batching.value = false
  }
}

onMounted(async () => {
  const category = Number(route.query.category)
  if (category) filters.category_id = category
  if (route.query.sort) filters.sort = String(route.query.sort)
  await loadCategories()
  await load()
  if (route.query.new === '1') {
    openCreate()
    const query = { ...route.query }
    delete query.new
    router.replace({ query })
  }
})
</script>

<style scoped>
.head-actions i {
  margin-right: 4px;
}
.filter-panel {
  padding: 14px 18px;
  margin-bottom: 14px;
}
.filter-row {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
}
.search-input {
  width: 280px;
}
.filter-select {
  width: 170px;
}
.filter-select.small {
  width: 132px;
}
.filter-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.filter-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}
.link-mobile-meta {
  display: none;
}
.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  padding: 10px 16px;
  border-radius: 12px;
  background: color-mix(in srgb, var(--accent) 7%, #fff);
  border: 1px solid color-mix(in srgb, var(--accent) 22%, #fff);
}
.batch-count {
  font-size: 12px;
  color: #475467;
}
.batch-count i {
  color: var(--accent);
  margin-right: 4px;
}
.batch-count strong {
  color: var(--accent);
}
.batch-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.batch-actions i {
  margin-right: 2px;
}
.table-panel {
  overflow: hidden;
}
.head-tools {
  display: flex;
  align-items: center;
  gap: 12px;
}
.ai-entry {
  border-color: color-mix(in srgb, var(--accent) 30%, #fff);
  color: color-mix(in srgb, var(--accent), #0b4a7a 18%);
  background: var(--accent-soft);
}
.ai-entry:hover {
  color: #fff;
  background: var(--accent);
  border-color: var(--accent);
}
.ai-entry i {
  margin-right: 4px;
}
.category-row {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
}
.ai-pick-btn {
  flex: none;
  padding: 8px 11px;
  color: var(--accent);
}
.panel-link {
  font-size: 11.5px;
  color: var(--accent);
}
.panel-link i {
  margin-right: 4px;
}
.link-cell {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 0;
}
.link-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}
.link-title {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13.5px;
  font-weight: 600;
  color: #1e293b;
}
.link-title span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 320px;
}
.top-icon {
  font-size: 9px;
  color: #f59e0b;
}
.private-icon {
  font-size: 9px;
  color: #b45309;
}
.link-url {
  font-size: 11.5px;
  color: #a3aebd;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 340px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.link-url i {
  font-size: 7px;
  opacity: 0.7;
}
.link-url:hover {
  color: var(--accent);
}
.category-pill {
  display: inline-block;
  font-size: 11.5px;
  color: #475467;
  background: #f1f5f9;
  border-radius: 6px;
  padding: 2px 8px;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.weight {
  font-size: 12px;
  color: #64748b;
  font-variant-numeric: tabular-nums;
}
.clicks {
  font-size: 11.5px;
  color: #64748b;
}
.clicks i {
  font-size: 8px;
  color: #94a3b8;
  margin-right: 2px;
}
.visibility {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
  color: #16a34a;
}
.visibility.private {
  color: #b45309;
}
.date-text {
  font-size: 11.5px;
  color: #94a3b8;
}
.pagination-wrap {
  padding: 4px 18px 8px;
  border-top: 1px solid #f1f5f9;
}
.table-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 40px 0;
  color: #b6c2d1;
}
.table-empty i {
  font-size: 26px;
}
.table-empty p {
  margin: 0;
  font-size: 12px;
}
.form-hint {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 9px 12px;
  margin-bottom: 16px;
  border-radius: 9px;
  background: #f0f9ff;
  border: 1px solid #e0f2fe;
  color: #0369a1;
  font-size: 11px;
}
.url-row {
  display: flex;
  gap: 8px;
  width: 100%;
}
.url-row .el-input {
  flex: 1;
}
.preview-card {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 12px 14px;
  margin-bottom: 18px;
  border-radius: 12px;
  border: 1px dashed #dbe4ef;
  background: #f8fafc;
}
.preview-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}
.preview-info strong {
  font-size: 12.5px;
  color: #334155;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.preview-info span {
  font-size: 10.5px;
  color: #a3aebd;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.preview-badge {
  font-size: 9.5px;
  color: #b45309;
  background: #fef3c7;
  padding: 2px 7px;
  border-radius: 99px;
  flex: none;
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}
.field-tip {
  margin: 4px 0 0;
  font-size: 10px;
  color: #a3aebd;
}
.switch-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.switch-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid #eef2f7;
  background: #fafbfd;
}
.switch-item div {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}
.switch-item strong {
  font-size: 11.5px;
  color: #334155;
}
.switch-item span {
  font-size: 9.5px;
  color: #a3aebd;
}
.drawer-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid #f1f5f9;
}
@media (max-width: 1000px) {
  .search-input {
    width: 220px;
  }
  .filter-select {
    width: 150px;
  }
}
@media (max-width: 720px) {
  .search-input,
  .filter-select,
  .filter-select.small {
    width: 100%;
  }
  .filter-panel {
    padding: 12px;
  }
  .filter-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }
  .search-input,
  .category-filter,
  .filter-actions {
    grid-column: 1 / -1;
  }
  .filter-actions .el-button {
    flex: 1;
  }
  .batch-bar {
    flex-direction: column;
    align-items: flex-start;
  }
  .form-grid,
  .switch-grid {
    grid-template-columns: 1fr;
  }
  .link-mobile-meta {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 4px 8px;
    margin-top: 3px;
    font-size: 10px;
    color: #94a3b8;
  }
  .link-mobile-meta .mini-cat {
    color: #475467;
    background: #f1f5f9;
    border-radius: 5px;
    padding: 1px 6px;
  }
  .link-mobile-meta .private {
    color: #b45309;
  }
  .link-mobile-meta i {
    font-size: 8px;
    margin-right: 2px;
  }
  .link-title span {
    max-width: 100%;
  }
  .link-url {
    max-width: 100%;
  }
}
</style>
