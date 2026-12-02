<template>
  <div class="page users-page">
    <div class="page-head">
      <div>
        <h1>用户管理</h1>
        <p>管理系统账号与权限，至少保留一名可用管理员</p>
      </div>
      <div class="head-actions">
        <el-button :loading="loading" plain round @click="load">
          <i class="fa-solid fa-rotate" /> 刷新
        </el-button>
        <el-button type="primary" round @click="openCreate">
          <i class="fa-solid fa-plus" /> 新建用户
        </el-button>
      </div>
    </div>

    <div class="mini-grid">
      <div class="mini-card">
        <span class="mini-icon blue"><i class="fa-solid fa-users" /></span>
        <div><strong>{{ total }}</strong><span>账号总数</span></div>
      </div>
      <div class="mini-card">
        <span class="mini-icon green"><i class="fa-solid fa-user-shield" /></span>
        <div><strong>{{ adminCount }}</strong><span>管理员</span></div>
      </div>
      <div class="mini-card">
        <span class="mini-icon amber"><i class="fa-solid fa-user-check" /></span>
        <div><strong>{{ activeCount }}</strong><span>启用账号</span></div>
      </div>
      <div class="mini-card">
        <span class="mini-icon red"><i class="fa-solid fa-user-slash" /></span>
        <div><strong>{{ total - activeCount }}</strong><span>已禁用</span></div>
      </div>
    </div>

    <section class="panel table-panel">
      <div class="panel-head">
        <div>
          <h2>账号列表</h2>
          <p class="sub">普通用户只能登录查看私有书签，不能进入管理后台</p>
        </div>
        <el-input
          v-model="keyword"
          class="user-search"
          placeholder="搜索用户名 / 昵称 / 邮箱"
          clearable
          size="small"
          @keyup.enter="applySearch"
          @clear="applySearch"
        >
          <template #prefix><i class="fa-solid fa-magnifying-glass" /></template>
        </el-input>
      </div>

      <el-table v-loading="loading" :data="items" row-key="id">
        <el-table-column label="用户" :min-width="nameMinWidth">
          <template #default="{ row }">
            <div class="user-cell">
              <span class="user-avatar" :class="{ admin: row.role === 'admin' }">
                {{ (row.nickname || row.username).slice(0, 1) }}
              </span>
              <div class="user-info">
                <strong>
                  {{ row.nickname || row.username }}
                  <span v-if="row.id === auth.user?.id" class="self-tag">当前账号</span>
                </strong>
                <span>@{{ row.username }}</span>
                <div v-if="compactMeta" class="user-mobile-meta">
                  <em v-if="!showRole" :class="row.role">{{ row.role === 'admin' ? '管理员' : '普通用户' }}</em>
                  <em v-if="!showStatus" :class="{ disabled: !row.is_active }">{{ row.is_active ? '启用' : '禁用' }}</em>
                  <em v-if="!showEmail && row.email" class="mobile-email">{{ row.email }}</em>
                  <el-switch
                    v-if="!showStatus"
                    :model-value="row.is_active"
                    size="small"
                    :disabled="row.id === auth.user?.id || togglingId === row.id"
                    @change="toggleActive(row, $event)"
                  />
                </div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="角色" width="120" v-if="showRole">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'primary' : 'info'" effect="light" size="small">
              <i :class="row.role === 'admin' ? 'fa-solid fa-crown' : 'fa-regular fa-user'" />
              {{ row.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="邮箱" min-width="180" v-if="showEmail">
          <template #default="{ row }">
            <span class="email">{{ row.email || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" v-if="showStatus">
          <template #default="{ row }">
            <el-switch
              :model-value="row.is_active"
              :disabled="row.id === auth.user?.id || togglingId === row.id"
              @change="toggleActive(row, $event)"
            />
          </template>
        </el-table-column>
        <el-table-column label="最后登录" width="150" v-if="showLastLogin">
          <template #default="{ row }">
            <span class="date-text">{{ row.last_login_at ? formatDate(row.last_login_at, true) : '从未登录' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="130" v-if="showCreated">
          <template #default="{ row }">
            <span class="date-text">{{ formatDate(row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right" align="right">
          <template #default="{ row }">
            <el-tooltip content="编辑用户" placement="top">
              <el-button link type="primary" @click="openEdit(row)">
                <i class="fa-solid fa-pen" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="重置密码" placement="top">
              <el-button link @click="openReset(row)">
                <i class="fa-solid fa-key" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除用户" placement="top">
              <el-button
                link
                type="danger"
                :disabled="row.id === auth.user?.id"
                @click="removeUser(row)"
              >
                <i class="fa-solid fa-trash-can" />
              </el-button>
            </el-tooltip>
          </template>
        </el-table-column>
        <template #empty>
          <div class="table-empty">
            <i class="fa-regular fa-user" />
            <p>没有找到用户</p>
          </div>
        </template>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="load"
        />
      </div>
    </section>

    <el-dialog
      v-model="dialogVisible"
      :title="editing ? '编辑用户' : '新建用户'"
      width="520px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-grid">
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" :disabled="Boolean(editing)" placeholder="登录用户名" maxlength="32" />
          </el-form-item>
          <el-form-item label="昵称">
            <el-input v-model="form.nickname" placeholder="显示名称" maxlength="32" />
          </el-form-item>
        </div>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="可选，用于联系" maxlength="120" />
        </el-form-item>
        <div class="form-grid">
          <el-form-item label="角色">
            <el-radio-group v-model="form.role">
              <el-radio-button value="admin">管理员</el-radio-button>
              <el-radio-button value="user">普通用户</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="状态">
            <el-switch v-model="form.is_active" active-text="启用" inactive-text="禁用" />
          </el-form-item>
        </div>
        <el-form-item v-if="!editing" label="登录密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="至少 6 位字符" />
        </el-form-item>
        <el-alert
          v-if="editing"
          title="如需修改密码，请使用列表中的「密码」按钮"
          type="info"
          :closable="false"
          class="form-note"
        />
      </el-form>
      <template #footer>
        <el-button round @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" round :loading="saving" @click="save">
          {{ editing ? '保存修改' : '创建用户' }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resetVisible" title="重置密码" width="420px" destroy-on-close>
      <p class="reset-hint">
        正在为 <strong>{{ resetTarget?.nickname || resetTarget?.username }}</strong> 设置新密码。
      </p>
      <el-form ref="resetFormRef" :model="resetForm" :rules="resetRules" label-position="top">
        <el-form-item label="新密码" prop="password">
          <el-input v-model="resetForm.password" type="password" show-password placeholder="至少 6 位字符" />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm">
          <el-input v-model="resetForm.confirm" type="password" show-password placeholder="再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button round @click="resetVisible = false">取消</el-button>
        <el-button type="primary" round :loading="resetting" @click="confirmReset">确认重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userApi, errorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { formatDate } from '@/utils/format'
import { useViewport } from '@/composables/useViewport'

const auth = useAuthStore()
const viewportWidth = useViewport()
const items = ref([])
const total = ref(0)
const summary = ref({ admins: 0, active: 0, disabled: 0 })
const loading = ref(true)
const saving = ref(false)
const resetting = ref(false)
const togglingId = ref(null)
const page = ref(1)
const pageSize = 20
const keyword = ref('')
const dialogVisible = ref(false)
const resetVisible = ref(false)
const editing = ref(null)
const resetTarget = ref(null)
const formRef = ref(null)
const resetFormRef = ref(null)

const form = reactive({
  username: '',
  nickname: '',
  email: '',
  role: 'user',
  is_active: true,
  password: '',
})

const resetForm = reactive({ password: '', confirm: '' })

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 32, message: '用户名长度为 2-32 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
}

const resetRules = {
  password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== resetForm.password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

const adminCount = computed(() => summary.value.admins || 0)
const activeCount = computed(() => summary.value.active || 0)

const showRole = computed(() => viewportWidth.value > 700)
const showEmail = computed(() => viewportWidth.value > 1200)
const showStatus = computed(() => viewportWidth.value > 620)
const showLastLogin = computed(() => viewportWidth.value > 1250)
const showCreated = computed(() => viewportWidth.value > 1350)
const compactMeta = computed(() => viewportWidth.value <= 700)
const nameMinWidth = computed(() => (viewportWidth.value <= 620 ? 200 : 230))

async function load() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize }
    if (keyword.value.trim()) params.q = keyword.value.trim()
    const { data } = await userApi.list(params)
    items.value = data.items || []
    total.value = data.total || 0
    summary.value = data.summary || {
      admins: items.value.filter((item) => item.role === 'admin').length,
      active: items.value.filter((item) => item.is_active).length,
      disabled: items.value.filter((item) => !item.is_active).length,
    }
  } catch (err) {
    ElMessage.error(errorMessage(err, '加载用户失败'))
  } finally {
    loading.value = false
  }
}

function applySearch() {
  page.value = 1
  load()
}

function resetFormData() {
  Object.assign(form, {
    username: '',
    nickname: '',
    email: '',
    role: 'user',
    is_active: true,
    password: '',
  })
}

function openCreate() {
  editing.value = null
  resetFormData()
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    username: row.username,
    nickname: row.nickname || '',
    email: row.email || '',
    role: row.role,
    is_active: row.is_active,
    password: '',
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
    if (editing.value) {
      await userApi.update(editing.value.id, {
        nickname: form.nickname,
        email: form.email,
        role: form.role,
        is_active: form.is_active,
      })
      ElMessage.success('用户信息已更新')
    } else {
      await userApi.create({
        username: form.username.trim(),
        password: form.password,
        nickname: form.nickname,
        email: form.email,
        role: form.role,
        is_active: form.is_active,
      })
      ElMessage.success('用户已创建')
    }
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function toggleActive(row, value) {
  if (!value) {
    try {
      await ElMessageBox.confirm(`确定禁用账号「${row.username}」吗？`, '禁用账号', {
        type: 'warning',
        confirmButtonText: '禁用',
        cancelButtonText: '取消',
      })
    } catch {
      return
    }
  }
  togglingId.value = row.id
  try {
    await userApi.update(row.id, { is_active: value })
    row.is_active = value
    ElMessage.success(value ? '账号已启用' : '账号已禁用')
  } catch (err) {
    ElMessage.error(errorMessage(err, '操作失败'))
  } finally {
    togglingId.value = null
  }
}

function openReset(row) {
  resetTarget.value = row
  resetForm.password = ''
  resetForm.confirm = ''
  resetVisible.value = true
}

async function confirmReset() {
  try {
    await resetFormRef.value?.validate()
  } catch {
    return
  }
  resetting.value = true
  try {
    await userApi.update(resetTarget.value.id, { password: resetForm.password })
    ElMessage.success('密码已重置')
    resetVisible.value = false
  } catch (err) {
    ElMessage.error(errorMessage(err, '重置失败'))
  } finally {
    resetting.value = false
  }
}

async function removeUser(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除用户「${row.username}」吗？该操作不可撤销。`,
      '删除用户',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    await userApi.remove(row.id)
    ElMessage.success('用户已删除')
    await load()
  } catch (err) {
    ElMessage.error(errorMessage(err, '删除失败'))
  }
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
.mini-icon.red {
  background: #ffe4e6;
  color: #e11d48;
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
.user-search {
  width: 230px;
}
.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 3px 0;
}
.user-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 13px;
  font-weight: 700;
  background: linear-gradient(135deg, #94a3b8, #64748b);
  flex: none;
}
.user-avatar.admin {
  background: linear-gradient(135deg, #38bdf8, var(--accent));
}
.user-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}
.user-info strong {
  font-size: 13px;
  color: #1e293b;
  display: flex;
  align-items: center;
  gap: 5px;
}
.self-tag {
  font-size: 8.5px;
  color: #0369a1;
  background: #e0f2fe;
  border-radius: 99px;
  padding: 0 6px;
  font-weight: 500;
}
.user-info > span {
  font-size: 10px;
  color: #a3aebd;
}
.user-mobile-meta {
  display: none;
}
.email {
  font-size: 11px;
  color: #64748b;
}
.date-text {
  font-size: 11px;
  color: #94a3b8;
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}
.form-note {
  border-radius: 9px;
  margin-top: 4px;
}
.reset-hint {
  margin: 0 0 14px;
  font-size: 12px;
  color: #64748b;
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
@media (max-width: 900px) {
  .mini-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .panel-head {
    flex-wrap: wrap;
  }
  .user-search {
    width: 100%;
  }
}
@media (max-width: 640px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 700px) {
  .user-mobile-meta {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 3px 6px;
    margin-top: 3px;
    max-width: none;
  }
  .user-mobile-meta em {
    font-style: normal;
    font-size: 9px;
    color: #64748b;
    background: #f1f5f9;
    border-radius: 4px;
    padding: 1px 5px;
    white-space: nowrap;
  }
  .user-mobile-meta em.mobile-email {
    max-width: 120px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .user-mobile-meta em.admin {
    color: #0369a1;
    background: #e0f2fe;
  }
  .user-mobile-meta em.disabled {
    color: #b91c1c;
    background: #fee2e2;
  }
  .user-info > span:not(.user-mobile-meta) {
    max-width: 190px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .user-search {
    width: 100%;
  }
}
</style>
