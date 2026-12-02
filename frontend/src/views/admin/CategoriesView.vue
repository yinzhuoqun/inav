<template>
  <div class="page categories-page">
    <div class="page-head">
      <div>
        <h1>分类管理</h1>
        <p>用两级分类整理书签，权重越大排序越靠前</p>
      </div>
      <div class="head-actions">
        <el-button :loading="loading" plain round @click="load">
          <i class="fa-solid fa-rotate" /> 刷新
        </el-button>
        <el-button type="primary" round @click="openCreate">
          <i class="fa-solid fa-plus" /> 新建分类
        </el-button>
      </div>
    </div>

    <div class="mini-grid">
      <div class="mini-card">
        <span class="mini-icon blue"><i class="fa-solid fa-layer-group" /></span>
        <div><strong>{{ items.length }}</strong><span>全部分类</span></div>
      </div>
      <div class="mini-card">
        <span class="mini-icon green"><i class="fa-solid fa-folder-tree" /></span>
        <div><strong>{{ rootCount }}</strong><span>一级分类</span></div>
      </div>
      <div class="mini-card">
        <span class="mini-icon amber"><i class="fa-solid fa-diagram-project" /></span>
        <div><strong>{{ childCount }}</strong><span>子分类</span></div>
      </div>
      <div class="mini-card">
        <span class="mini-icon violet"><i class="fa-solid fa-lock" /></span>
        <div><strong>{{ privateCount }}</strong><span>私密分类</span></div>
      </div>
    </div>

    <section class="panel table-panel">
      <div class="panel-head">
        <div>
          <h2>分类列表</h2>
          <p class="sub">拖拽排序暂未开放，可通过权重调整展示顺序</p>
        </div>
        <div class="head-tools">
          <el-input
            v-model="keyword"
            placeholder="搜索分类名称"
            clearable
            size="small"
            class="cat-search"
          >
            <template #prefix><i class="fa-solid fa-magnifying-glass" /></template>
          </el-input>
          <el-button size="small" plain @click="toggleExpand">
            {{ expandAll ? '收起全部' : '展开全部' }}
          </el-button>
        </div>
      </div>

      <el-table
        ref="tableRef"
        v-loading="loading"
        :data="displayTree"
        row-key="id"
        :tree-props="{ children: 'children' }"
        :default-expand-all="expandAll"
        :indent="22"
        class="cat-table"
      >
        <el-table-column label="分类名称" :min-width="nameMinWidth">
          <template #default="{ row }">
            <div class="cat-name-cell" :class="{ 'is-child': row.parent_id }">
              <CategoryIcon :icon="row.icon" :size="34" />
              <div class="cat-name-text">
                <strong>{{ row.name }}</strong>
                <span v-if="row.description">{{ row.description }}</span>
                <span v-else class="faint">暂无描述</span>
                <span class="cat-mobile-meta">
                  <em v-if="row.parent_id" class="child-tag">子分类</em>
                  <em>{{ subtreeCount(row) }} 书签</em>
                  <em>权重 {{ row.weight }}</em>
                  <em :class="{ private: row.is_private }">
                    <i :class="row.is_private ? 'fa-solid fa-lock' : 'fa-solid fa-globe'" />
                    {{ row.is_private ? '仅登录可见' : '公开' }}
                  </em>
                </span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="层级" width="120" v-if="showLevel">
          <template #default="{ row }">
            <el-tag v-if="!row.parent_id" size="small" effect="plain" type="primary">一级分类</el-tag>
            <el-tag v-else size="small" effect="plain" type="info">子分类</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="书签数" width="100" align="center" v-if="showCount">
          <template #default="{ row }">
            <router-link :to="`/admin/links?category=${row.id}`" class="count-link" title="包含子分类">
              {{ subtreeCount(row) }}
            </router-link>
          </template>
        </el-table-column>
        <el-table-column label="权重" width="90" align="center" v-if="showWeight">
          <template #default="{ row }">
            <span class="weight-value">{{ row.weight }}</span>
          </template>
        </el-table-column>
        <el-table-column label="可见性" width="110" v-if="showVisibility">
          <template #default="{ row }">
            <span class="visibility" :class="{ private: row.is_private }">
              <i :class="row.is_private ? 'fa-solid fa-lock' : 'fa-solid fa-globe'" />
              {{ row.is_private ? '仅登录可见' : '公开' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="140" v-if="showUpdated">
          <template #default="{ row }">
            <span class="date-text">{{ formatDate(row.updated_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right" align="right">
          <template #default="{ row }">
            <el-tooltip content="编辑分类" placement="top">
              <el-button link type="primary" @click="openEdit(row)">
                <i class="fa-solid fa-pen" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除分类" placement="top">
              <el-button link type="danger" @click="removeCategory(row)">
                <i class="fa-solid fa-trash-can" />
              </el-button>
            </el-tooltip>
          </template>
        </el-table-column>
        <template #empty>
          <div class="table-empty">
            <i class="fa-regular fa-folder-open" />
            <p>还没有分类，先创建第一个分类吧</p>
            <el-button type="primary" round size="small" @click="openCreate">新建分类</el-button>
          </div>
        </template>
      </el-table>
    </section>

    <el-dialog
      v-model="dialogVisible"
      :title="editing ? '编辑分类' : '新建分类'"
      width="600px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-grid">
          <el-form-item label="分类名称" prop="name">
            <el-input v-model="form.name" placeholder="例如：开发工具" maxlength="40" show-word-limit />
          </el-form-item>
          <el-form-item label="父级分类">
            <el-select
              v-model="form.parent_id"
              placeholder="无（作为一级分类）"
              clearable
              style="width: 100%"
              :disabled="editingHasChildren"
            >
              <el-option
                v-for="item in parentOptions"
                :key="item.id"
                :label="`${item.name}（${subtreeCount(item)}）`"
                :value="item.id"
              />
            </el-select>
            <p v-if="editingHasChildren" class="field-tip">该分类下还有子分类，不能移动为其他分类的子级</p>
          </el-form-item>
        </div>

        <el-form-item label="分类图标">
          <div class="icon-picker">
            <button
              v-for="icon in iconPresets"
              :key="icon"
              type="button"
              class="icon-option"
              :class="{ active: form.icon === icon }"
              :title="icon"
              @click="form.icon = icon"
            >
              <i :class="icon" />
            </button>
            <el-input v-model="form.icon" placeholder="自定义 Font Awesome 类名" class="icon-input">
              <template #prepend><CategoryIcon :icon="form.icon" :size="24" /></template>
            </el-input>
          </div>
        </el-form-item>

        <div class="form-grid">
          <el-form-item label="权重">
            <el-input-number v-model="form.weight" :min="0" :max="9999" controls-position="right" style="width: 100%" />
            <p class="field-tip">数值越大，前台排序越靠前</p>
          </el-form-item>
          <el-form-item label="可见性">
            <div class="switch-row">
              <el-switch v-model="form.is_private" />
              <span>{{ form.is_private ? '仅登录管理员可见' : '公开显示在首页' }}</span>
            </div>
          </el-form-item>
        </div>

        <el-form-item label="分类描述">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="简单介绍这个分类，会显示在首页分类标题下方"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button round @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" round :loading="saving" @click="save">
          {{ editing ? '保存修改' : '创建分类' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import CategoryIcon from '@/components/CategoryIcon.vue'
import { categoryApi, errorMessage } from '@/api'
import { formatDate } from '@/utils/format'
import { useViewport } from '@/composables/useViewport'

const items = ref([])
const viewportWidth = useViewport()
const loading = ref(true)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref(null)
const keyword = ref('')
const expandAll = ref(true)
const tableRef = ref(null)
const formRef = ref(null)

const iconPresets = [
  'fa fa-briefcase',
  'fa fa-code',
  'fa fa-book',
  'fa fa-wrench',
  'fa fa-lock',
  'fa fa-star',
  'fa fa-cloud',
  'fa fa-server',
  'fa fa-database',
  'fa fa-paint-brush',
  'fa fa-camera',
  'fa fa-music',
  'fa fa-film',
  'fa fa-gamepad',
  'fa fa-newspaper',
  'fa fa-graduation-cap',
  'fa fa-chart-line',
  'fa fa-heart',
  'fa fa-house',
  'fa fa-link',
  'fa fa-folder',
  'fa fa-gear',
  'fa fa-shield-halved',
  'fa fa-bolt',
]

const form = reactive({
  name: '',
  icon: 'fa fa-folder',
  description: '',
  weight: 0,
  is_private: false,
  parent_id: null,
})

const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
}

const rootCount = computed(() => items.value.filter((item) => !item.parent_id).length)
const childCount = computed(() => items.value.filter((item) => item.parent_id).length)
const privateCount = computed(() => items.value.filter((item) => item.is_private).length)
const editingHasChildren = computed(
  () => Boolean(editing.value && items.value.some((item) => item.parent_id === editing.value.id))
)
const showLevel = computed(() => viewportWidth.value > 760)
const showWeight = computed(() => viewportWidth.value > 1100)
const showCount = computed(() => viewportWidth.value > 760)
const showVisibility = computed(() => viewportWidth.value > 900)
const showUpdated = computed(() => viewportWidth.value > 1350)
const nameMinWidth = computed(() => (viewportWidth.value <= 620 ? 200 : 240))

function subtreeCount(category) {
  const children = items.value.filter((item) => item.parent_id === category.id)
  return (category.link_count || 0) + children.reduce((sum, child) => sum + subtreeCount(child), 0)
}

const parentOptions = computed(() =>
  items.value.filter(
    (item) => !item.parent_id && (!editing.value || item.id !== editing.value.id)
  )
)

const treeData = computed(() => {
  const roots = items.value
    .filter((item) => !item.parent_id)
    .map((item) => {
      const children = items.value.filter((child) => child.parent_id === item.id)
      return { ...item, children: children.length ? children : undefined }
    })
  return roots
})

const displayTree = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  if (!query) return treeData.value
  const filterNode = (node) => {
    const children = (node.children || []).map(filterNode).filter(Boolean)
    const match = `${node.name} ${node.description || ''}`.toLowerCase().includes(query)
    if (!match && !children.length) return null
    return { ...node, children: children.length ? children : undefined }
  }
  return treeData.value.map(filterNode).filter(Boolean)
})

async function load() {
  loading.value = true
  try {
    const { data } = await categoryApi.list()
    items.value = data.items || []
  } catch (err) {
    ElMessage.error(errorMessage(err, '加载分类失败'))
  } finally {
    loading.value = false
  }
}

function resetForm() {
  Object.assign(form, {
    name: '',
    icon: 'fa fa-folder',
    description: '',
    weight: 0,
    is_private: false,
    parent_id: null,
  })
}

function openCreate() {
  editing.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    name: row.name,
    icon: row.icon || 'fa fa-folder',
    description: row.description || '',
    weight: row.weight || 0,
    is_private: Boolean(row.is_private),
    parent_id: row.parent_id || null,
  })
  dialogVisible.value = true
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
      name: form.name.trim(),
      icon: form.icon || 'fa fa-folder',
      description: form.description,
      weight: form.weight,
      is_private: form.is_private,
      parent_id: form.parent_id || null,
    }
    if (editing.value) {
      await categoryApi.update(editing.value.id, payload)
      ElMessage.success('分类已更新')
    } else {
      await categoryApi.create(payload)
      ElMessage.success('分类已创建')
    }
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function removeCategory(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除分类「${row.name}」吗？该操作不可撤销。`,
      '删除分类',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    await categoryApi.remove(row.id)
    ElMessage.success('分类已删除')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '删除失败'))
  }
}

function toggleExpand() {
  expandAll.value = !expandAll.value
  nextTick(() => {
    const table = tableRef.value
    if (!table) return
    const toggle = (rows) => {
      rows.forEach((row) => {
        table.toggleRowExpansion(row, expandAll.value)
        if (row.children?.length) toggle(row.children)
      })
    }
    toggle(treeData.value)
  })
}

onMounted(load)
</script>

<style scoped>
.head-actions i {
  margin-right: 4px;
}
.mini-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 13px;
  margin-bottom: 16px;
}
.mini-card {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 14px 16px;
  background: #fff;
  border: 1px solid #e8edf4;
  border-radius: 14px;
}
.mini-icon {
  width: 36px;
  height: 36px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  font-size: 14px;
}
.mini-icon.blue {
  background: #e0f2fe;
  color: #0284c7;
}
.mini-icon.green {
  background: #d1fae5;
  color: #059669;
}
.mini-icon.amber {
  background: #fef3c7;
  color: #d97706;
}
.mini-icon.violet {
  background: #ede9fe;
  color: #7c3aed;
}
.mini-card div {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}
.mini-card strong {
  font-size: 19px;
  font-weight: 800;
  color: #0f172a;
}
.mini-card span {
  font-size: 10px;
  color: #94a3b8;
}
.table-panel {
  overflow: hidden;
}
.head-tools {
  display: flex;
  align-items: center;
  gap: 8px;
}
.cat-search {
  width: 190px;
}
.cat-search :deep(.el-input__wrapper) {
  border-radius: 8px;
}
.cat-name-cell {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 3px 0;
}
.cat-name-cell.is-child {
  position: relative;
  padding-left: 18px;
}
.cat-name-cell.is-child::before {
  content: '';
  position: absolute;
  left: 4px;
  top: 50%;
  width: 8px;
  height: 1px;
  background: #dbe4ef;
}
.cat-name-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}
.cat-name-text strong {
  font-size: 13.5px;
  color: #1e293b;
  font-weight: 600;
}
.cat-name-text span {
  font-size: 11px;
  color: #94a3b8;
  max-width: 380px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.cat-name-text .faint {
  color: #c2ccd9;
}
.cat-mobile-meta {
  display: none;
}
.count-link {
  display: inline-flex;
  min-width: 26px;
  justify-content: center;
  padding: 2px 8px;
  border-radius: 99px;
  background: #f1f5f9;
  color: #475467;
  font-size: 11px;
  font-weight: 600;
}
.count-link:hover {
  background: var(--accent-soft);
  color: var(--accent);
}
.weight-value {
  font-variant-numeric: tabular-nums;
  color: #64748b;
  font-size: 12px;
}
.visibility {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10.5px;
  color: #16a34a;
}
.visibility.private {
  color: #b45309;
}
.date-text {
  font-size: 11px;
  color: #94a3b8;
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
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}
.field-tip {
  margin: 4px 0 0;
  font-size: 10px;
  color: #a3aebd;
  line-height: 1.4;
}
.icon-picker {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}
.icon-option {
  width: 32px;
  height: 32px;
  border: 1px solid #e6ebf2;
  border-radius: 8px;
  background: #fff;
  color: #64748b;
  font-size: 12px;
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: all 0.15s ease;
}
.icon-option:hover {
  border-color: color-mix(in srgb, var(--accent) 40%, #fff);
  color: var(--accent);
  background: var(--accent-soft);
}
.icon-option.active {
  border-color: var(--accent);
  background: var(--accent);
  color: #fff;
  box-shadow: 0 4px 10px color-mix(in srgb, var(--accent) 30%, transparent);
}
.icon-input {
  width: 100%;
  margin-top: 4px;
}
.switch-row {
  display: flex;
  align-items: center;
  gap: 9px;
  height: 32px;
  font-size: 11.5px;
  color: #64748b;
}
@media (max-width: 900px) {
  .mini-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .head-tools {
    width: 100%;
  }
  .cat-search {
    flex: 1;
    width: auto;
  }
  .panel-head {
    flex-wrap: wrap;
  }
}
@media (max-width: 720px) {
  .cat-name-text .cat-mobile-meta {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 4px 8px;
    margin-top: 3px;
    max-width: none;
  }
  .cat-mobile-meta em {
    font-style: normal;
    font-size: 9.5px;
    color: #94a3b8;
    background: #f1f5f9;
    border-radius: 4px;
    padding: 1px 6px;
    white-space: nowrap;
  }
  .cat-mobile-meta em.private {
    color: #b45309;
    background: #fef3c7;
  }
  .cat-mobile-meta em.child-tag {
    color: #0369a1;
    background: #e0f2fe;
  }
  .cat-mobile-meta i {
    font-size: 8px;
    margin-right: 2px;
  }
  .cat-name-text span:not(.cat-mobile-meta) {
    max-width: 210px;
  }
  .cat-table :deep(.el-table__cell) {
    padding: 9px 0;
  }
}
</style>
