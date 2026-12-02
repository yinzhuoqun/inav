<template>
  <div class="page account-page">
    <div class="page-head">
      <div>
        <h1>个人中心</h1>
        <p>管理你的资料、登录密码与账号安全</p>
      </div>
    </div>

    <div class="account-grid">
      <section class="panel profile-panel">
        <div class="profile-banner">
          <div class="banner-ornament" />
          <span class="profile-avatar">{{ (auth.user?.nickname || auth.user?.username || 'A').slice(0, 1) }}</span>
          <div class="profile-name">
            <h2>{{ auth.user?.nickname || auth.user?.username || '管理员' }}</h2>
            <p>@{{ auth.user?.username }} · {{ auth.user?.role === 'admin' ? '超级管理员' : '普通用户' }}</p>
          </div>
          <span class="profile-badge">
            <i class="fa-solid fa-shield-halved" /> 已登录
          </span>
        </div>

        <div class="profile-stats">
          <div><span>账号创建</span><strong>{{ formatDate(auth.user?.created_at) }}</strong></div>
          <div><span>最后登录</span><strong>{{ auth.user?.last_login_at ? formatDate(auth.user.last_login_at, true) : '—' }}</strong></div>
          <div><span>账号状态</span><strong class="active-text"><i class="fa-solid fa-circle" /> 正常</strong></div>
        </div>

        <div class="panel-section">
          <h3><i class="fa-regular fa-pen-to-square" /> 基本资料</h3>
          <el-form ref="profileFormRef" :model="profileForm" :rules="profileRules" label-position="top">
            <div class="form-grid">
              <el-form-item label="用户名">
                <el-input :model-value="auth.user?.username" disabled />
              </el-form-item>
              <el-form-item label="昵称" prop="nickname">
                <el-input v-model="profileForm.nickname" maxlength="32" placeholder="显示名称" />
              </el-form-item>
            </div>
            <el-form-item label="邮箱">
              <el-input v-model="profileForm.email" maxlength="120" placeholder="可选，用于联系" />
            </el-form-item>
            <div class="form-actions">
              <el-button type="primary" round :loading="profileSaving" @click="saveProfile">
                保存资料
              </el-button>
            </div>
          </el-form>
        </div>

        <div class="panel-section">
          <h3><i class="fa-solid fa-key" /> 修改密码</h3>
          <p class="section-tip">修改成功后需要重新登录，所有设备上的旧登录状态将失效。</p>
          <el-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" label-position="top">
            <div class="form-grid three">
              <el-form-item label="原密码" prop="old_password">
                <el-input v-model="passwordForm.old_password" type="password" show-password placeholder="当前密码" />
              </el-form-item>
              <el-form-item label="新密码" prop="new_password">
                <el-input v-model="passwordForm.new_password" type="password" show-password placeholder="至少 6 位" />
              </el-form-item>
              <el-form-item label="确认新密码" prop="confirm">
                <el-input v-model="passwordForm.confirm" type="password" show-password placeholder="再次输入" />
              </el-form-item>
            </div>
            <div class="form-actions">
              <el-button type="primary" plain round :loading="passwordSaving" @click="changePassword">
                更新密码
              </el-button>
            </div>
          </el-form>
        </div>
      </section>

      <aside class="account-aside">
        <section class="panel tip-card">
          <div class="tip-head">
            <span class="tip-icon"><i class="fa-solid fa-lock" /></span>
            <div>
              <h3>账号安全建议</h3>
              <p>保护好你的书签数据</p>
            </div>
          </div>
          <ul class="tips">
            <li><i class="fa-solid fa-check" /> 使用 12 位以上、包含大小写与符号的密码</li>
            <li><i class="fa-solid fa-check" /> 不要在公共设备上保存登录状态</li>
            <li><i class="fa-solid fa-check" /> 定期在「导入与导出」备份数据</li>
            <li><i class="fa-solid fa-check" /> 私密分类仅登录后可见</li>
          </ul>
        </section>

        <section class="panel quick-card">
          <div class="tip-head">
            <span class="tip-icon blue"><i class="fa-solid fa-bolt" /></span>
            <div>
              <h3>快捷操作</h3>
              <p>常用管理入口</p>
            </div>
          </div>
          <div class="quick-links">
            <router-link to="/admin/links"><i class="fa-solid fa-link" /> 管理书签 <span>→</span></router-link>
            <router-link to="/admin/settings"><i class="fa-solid fa-sliders" /> 站点设置 <span>→</span></router-link>
            <router-link to="/admin/transfer"><i class="fa-solid fa-file-import" /> 数据备份 <span>→</span></router-link>
            <a href="/" target="_blank" rel="noopener"><i class="fa-solid fa-house" /> 查看前台 <span>→</span></a>
          </div>
        </section>

        <section class="panel version-card">
          <div class="version-logo"><i class="fa-solid fa-bookmark" /></div>
          <div>
            <strong>iNav v1.0.0</strong>
            <span>FastAPI + Vue 3 + SQLAlchemy</span>
          </div>
          <a href="/docs" target="_blank" rel="noopener" class="version-link">API 文档</a>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authApi, errorMessage } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { formatDate } from '@/utils/format'

const router = useRouter()
const auth = useAuthStore()
const profileFormRef = ref(null)
const passwordFormRef = ref(null)
const profileSaving = ref(false)
const passwordSaving = ref(false)

const profileForm = reactive({ nickname: '', email: '' })
const passwordForm = reactive({ old_password: '', new_password: '', confirm: '' })

const profileRules = {
  nickname: [{ required: true, message: '请输入昵称', trigger: 'blur' }],
}

const passwordRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== passwordForm.new_password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

async function saveProfile() {
  try {
    await profileFormRef.value?.validate()
  } catch {
    return
  }
  profileSaving.value = true
  try {
    const { data } = await authApi.updateProfile({
      nickname: profileForm.nickname,
      email: profileForm.email,
    })
    auth.user = data
    ElMessage.success('资料已保存')
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    profileSaving.value = false
  }
}

async function changePassword() {
  try {
    await passwordFormRef.value?.validate()
  } catch {
    return
  }
  passwordSaving.value = true
  try {
    await authApi.changePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password,
    })
    ElMessage.success('密码已修改，请重新登录')
    await auth.logout()
    router.replace('/admin/login')
  } catch (err) {
    ElMessage.error(errorMessage(err, '修改密码失败'))
  } finally {
    passwordSaving.value = false
  }
}

onMounted(async () => {
  await auth.init()
  profileForm.nickname = auth.user?.nickname || auth.user?.username || ''
  profileForm.email = auth.user?.email || ''
})
</script>

<style scoped>
.account-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 310px;
  gap: 15px;
  align-items: start;
}
.profile-panel {
  overflow: hidden;
}
.profile-banner {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 26px 26px 22px;
  color: #fff;
  background: linear-gradient(135deg, #0b1220, #1e3a5f 60%, #0c4a6e);
  overflow: hidden;
}
.banner-ornament {
  position: absolute;
  width: 280px;
  height: 280px;
  border-radius: 50%;
  right: -100px;
  top: -160px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.35), transparent 68%);
}
.profile-avatar {
  position: relative;
  z-index: 1;
  width: 60px;
  height: 60px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 23px;
  font-weight: 800;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  box-shadow: 0 10px 26px rgba(30, 159, 255, 0.35);
  border: 2px solid rgba(255, 255, 255, 0.25);
  flex: none;
}
.profile-name {
  position: relative;
  z-index: 1;
  min-width: 0;
}
.profile-name h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.3px;
}
.profile-name p {
  margin: 3px 0 0;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.6);
}
.profile-badge {
  position: relative;
  z-index: 1;
  margin-left: auto;
  font-size: 10px;
  color: #bbf7d0;
  background: rgba(16, 185, 129, 0.18);
  border: 1px solid rgba(52, 211, 153, 0.3);
  padding: 4px 10px;
  border-radius: 99px;
  white-space: nowrap;
}
.profile-badge i {
  margin-right: 3px;
}
.profile-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  border-bottom: 1px solid #f1f5f9;
}
.profile-stats div {
  padding: 14px 24px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.profile-stats div + div {
  border-left: 1px solid #f1f5f9;
}
.profile-stats span {
  font-size: 9.5px;
  color: #a3aebd;
}
.profile-stats strong {
  font-size: 12px;
  color: #334155;
  font-weight: 600;
}
.active-text {
  color: #059669 !important;
}
.active-text i {
  font-size: 7px;
  margin-right: 3px;
  vertical-align: middle;
}
.panel-section {
  padding: 22px 26px;
  border-bottom: 1px solid #f1f5f9;
}
.panel-section:last-child {
  border-bottom: 0;
}
.panel-section h3 {
  margin: 0 0 16px;
  font-size: 13.5px;
  font-weight: 700;
  color: #1e293b;
}
.panel-section h3 i {
  color: var(--accent);
  margin-right: 5px;
}
.section-tip {
  margin: -10px 0 14px;
  font-size: 10.5px;
  color: #a3aebd;
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}
.form-grid.three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.form-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 4px;
}
.account-aside {
  display: flex;
  flex-direction: column;
  gap: 15px;
  position: sticky;
  top: 84px;
}
.tip-card,
.quick-card {
  padding: 18px;
}
.tip-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.tip-icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  background: #fef3c7;
  color: #d97706;
  font-size: 13px;
  flex: none;
}
.tip-icon.blue {
  background: #e0f2fe;
  color: #0284c7;
}
.tip-head h3 {
  margin: 0;
  font-size: 12.5px;
  color: #1e293b;
}
.tip-head p {
  margin: 2px 0 0;
  font-size: 9.5px;
  color: #a3aebd;
}
.tips {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.tips li {
  display: flex;
  gap: 7px;
  font-size: 10.5px;
  line-height: 1.6;
  color: #94a3b8;
}
.tips i {
  color: #34d399;
  margin-top: 3px;
  font-size: 9px;
}
.quick-links {
  display: flex;
  flex-direction: column;
}
.quick-links a {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 4px;
  border-top: 1px dashed #eef2f7;
  font-size: 11.5px;
  color: #475467;
}
.quick-links a:first-child {
  border-top: 0;
}
.quick-links a i {
  width: 14px;
  color: #94a3b8;
  font-size: 10px;
}
.quick-links a span {
  margin-left: auto;
  color: #cbd5e1;
}
.quick-links a:hover {
  color: var(--accent);
}
.version-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
}
.version-logo {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 14px;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  flex: none;
}
.version-card div:nth-child(2) {
  display: flex;
  flex-direction: column;
  line-height: 1.35;
  min-width: 0;
}
.version-card strong {
  font-size: 11.5px;
  color: #334155;
}
.version-card span {
  font-size: 9px;
  color: #a3aebd;
}
.version-link {
  margin-left: auto;
  font-size: 9.5px;
  color: var(--accent);
  white-space: nowrap;
}
@media (max-width: 1000px) {
  .account-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .account-aside {
    position: static;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .version-card {
    grid-column: 1 / -1;
  }
}
@media (max-width: 700px) {
  .form-grid,
  .form-grid.three {
    grid-template-columns: minmax(0, 1fr);
  }
  .profile-stats {
    grid-template-columns: minmax(0, 1fr);
  }
  .profile-stats div + div {
    border-left: 0;
    border-top: 1px solid #f1f5f9;
  }
  .account-aside {
    grid-template-columns: minmax(0, 1fr);
  }
  .profile-badge {
    display: none;
  }
}
</style>
