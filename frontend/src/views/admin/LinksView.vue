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

    <LinkFormDrawer
      v-model="drawerVisible"
      :link="editing"
      :categories="categories"
      :default-category-id="filters.category_id || flatCategories[0]?.id || null"
      @saved="load"
    />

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
import LinkFormDrawer from '@/components/LinkFormDrawer.vue'
import { categoryApi, linkApi, errorMessage } from '@/api'
import { formatDate, hostOf } from '@/utils/format'
import { useViewport } from '@/composables/useViewport'

const route = useRoute()
const router = useRouter()
const viewportWidth = useViewport()
const tableRef = ref(null)
const items = ref([])
const categories = ref([])
const total = ref(0)
const loading = ref(true)
const batching = ref(false)
const drawerVisible = ref(false)
const batchMoveVisible = ref(false)
const aiDialogVisible = ref(false)
const batchTarget = ref(null)
const editing = ref(null)
const selection = ref([])

const filters = reactive({
  q: '',
  category_id: null,
  visibility: '',
  sort: 'weight',
  page: 1,
  page_size: 10,
})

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
  drawerVisible.value = true
}

function openEdit(row) {
  editing.value = row
  drawerVisible.value = true
}

function openLink(row) {
  window.open(row.url, '_blank', 'noopener,noreferrer')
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
