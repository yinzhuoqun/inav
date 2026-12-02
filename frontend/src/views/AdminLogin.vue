<template>
  <div class="login-page">
    <section class="login-visual">
      <div class="visual-grid" />
      <div class="visual-glow glow-one" />
      <div class="visual-glow glow-two" />

      <div class="visual-top">
        <a class="brand" href="/">
          <span class="brand-mark"><i class="fa-solid fa-bookmark" /></span>
          <span class="brand-name">iNav</span>
        </a>
        <span class="visual-badge">Self-hosted Bookmarks</span>
      </div>

      <div class="visual-copy">
        <p class="eyebrow">A CLEAN PLACE FOR YOUR LINKS</p>
        <h1>把常用的网站，<br />收进一个干净的导航页。</h1>
        <p class="lede">
          分类、搜索、统计与私有书签，一个后台全部搞定。数据存在你自己的数据库里。
        </p>
        <ul class="feature-list">
          <li><i class="fa-solid fa-layer-group" /> 两级分类与权重排序</li>
          <li><i class="fa-solid fa-magnifying-glass" /> 站内实时搜索与点击统计</li>
          <li><i class="fa-solid fa-database" /> SQLite 开箱即用，可切换 MySQL 8</li>
        </ul>
      </div>

      <div class="mock-window">
        <div class="mock-bar">
          <span class="dot red" /><span class="dot yellow" /><span class="dot green" />
          <span class="mock-address">https://nav.example.com</span>
        </div>
        <div class="mock-body">
          <div class="mock-side">
            <span class="mock-side-title" />
            <span class="mock-side-item active" />
            <span class="mock-side-item" />
            <span class="mock-side-item short" />
            <span class="mock-side-item" />
          </div>
          <div class="mock-content">
            <div class="mock-search" />
            <div class="mock-cards">
              <span v-for="index in 6" :key="index" class="mock-card">
                <i />
                <b />
              </span>
            </div>
            <div class="mock-cards second">
              <span v-for="index in 4" :key="index" class="mock-card">
                <i />
                <b />
              </span>
            </div>
          </div>
        </div>
      </div>

      <p class="visual-foot">FastAPI · Vue 3 · SQLAlchemy</p>
    </section>

    <section class="login-form-side">
      <a class="back-home" href="/">
        <i class="fa-solid fa-arrow-left" />
        返回首页
      </a>

      <div class="form-wrap">
        <div class="mobile-brand">
          <span class="brand-mark"><i class="fa-solid fa-bookmark" /></span>
          <span>iNav</span>
        </div>
        <h2>欢迎回来</h2>
        <p class="sub">登录 iNav 管理后台，继续整理你的书签。</p>

        <el-alert
          v-if="expired"
          title="登录状态已失效，请重新登录"
          type="warning"
          :closable="false"
          show-icon
          class="login-alert"
        />
        <el-alert
          v-if="error"
          :title="error"
          type="error"
          :closable="false"
          show-icon
          class="login-alert"
        />

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="submit">
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              size="large"
              placeholder="请输入管理员账号"
              :prefix-icon="User"
              autocomplete="username"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              placeholder="请输入登录密码"
              :prefix-icon="Lock"
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </el-form-item>

          <button class="login-btn" type="submit" :disabled="loading">
            <i v-if="loading" class="fa-solid fa-circle-notch fa-spin" />
            <span>{{ loading ? '正在登录…' : '登录后台' }}</span>
            <i v-if="!loading" class="fa-solid fa-arrow-right" />
          </button>
        </el-form>

        <div class="form-meta">
          <span><i class="fa-solid fa-lock" /> 仅授权管理员可访问</span>
          <a href="/">返回书签首页</a>
        </div>

        <div class="login-tip">
          <i class="fa-regular fa-circle-question" />
          首次部署后请及时在「个人中心」修改默认密码。
        </div>
      </div>

      <footer class="form-foot">
        © {{ year }} iNav · 一处部署，随处访问
      </footer>
    </section>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { errorMessage } from '@/api'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const formRef = ref(null)
const loading = ref(false)
const error = ref('')
const expired = ref(false)
const year = new Date().getFullYear()

const form = reactive({
  username: '',
  password: '',
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

onMounted(async () => {
  expired.value = route.query.expired === '1'
  await auth.init()
  if (auth.isLoggedIn && auth.user?.role === 'admin') {
    router.replace(route.query.redirect || '/admin')
  }
})

async function submit() {
  if (loading.value) return
  error.value = ''
  try {
    await formRef.value?.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    const data = await auth.login({ username: form.username.trim(), password: form.password })
    if (data.user?.role !== 'admin') {
      await auth.logout()
      error.value = '该账号没有管理员权限，请使用管理员账号登录'
      return
    }
    ElMessage.success('登录成功')
    router.replace(route.query.redirect || '/admin')
  } catch (err) {
    error.value = errorMessage(err, '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  background: #f6f8fb;
}
.login-visual {
  position: relative;
  width: 56%;
  min-height: 100vh;
  padding: 34px 48px 30px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  color: #fff;
  background: linear-gradient(145deg, #0b1220 0%, #111c33 42%, #0c2b46 100%);
}
.visual-grid {
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(148, 163, 184, 0.08) 1px, transparent 1px),
    linear-gradient(90deg, rgba(148, 163, 184, 0.08) 1px, transparent 1px);
  background-size: 52px 52px;
  mask-image: radial-gradient(circle at 55% 40%, #000, transparent 76%);
}
.visual-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(2px);
}
.glow-one {
  width: 560px;
  height: 560px;
  right: -220px;
  top: -160px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.28), transparent 66%);
}
.glow-two {
  width: 460px;
  height: 460px;
  left: -180px;
  bottom: -160px;
  background: radial-gradient(circle, rgba(16, 185, 129, 0.16), transparent 66%);
}
.visual-top {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
.brand-mark {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 17px;
  background: linear-gradient(135deg, #38bdf8, #1e9fff);
  box-shadow: 0 8px 22px rgba(56, 189, 248, 0.35);
}
.brand-name {
  font-size: 21px;
  font-weight: 800;
  letter-spacing: -0.4px;
}
.visual-badge {
  font-size: 10px;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  color: rgba(226, 232, 240, 0.55);
  border: 1px solid rgba(148, 163, 184, 0.25);
  border-radius: 99px;
  padding: 5px 12px;
}
.visual-copy {
  position: relative;
  z-index: 1;
  max-width: 540px;
  margin-top: 64px;
}
.eyebrow {
  margin: 0 0 12px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 3px;
  color: #38bdf8;
}
.visual-copy h1 {
  margin: 0;
  font-size: clamp(30px, 3.4vw, 46px);
  line-height: 1.24;
  letter-spacing: -1.4px;
  font-weight: 800;
  text-shadow: 0 10px 40px rgba(0, 0, 0, 0.35);
}
.lede {
  margin: 18px 0 0;
  max-width: 460px;
  font-size: 13.5px;
  line-height: 1.8;
  color: rgba(203, 213, 225, 0.78);
}
.feature-list {
  list-style: none;
  margin: 24px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.feature-list li {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12.5px;
  color: rgba(226, 232, 240, 0.82);
}
.feature-list i {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: rgba(56, 189, 248, 0.12);
  color: #38bdf8;
  font-size: 11px;
}
.mock-window {
  position: relative;
  z-index: 1;
  margin-top: auto;
  width: min(560px, 88%);
  border-radius: 16px;
  background: rgba(15, 23, 42, 0.72);
  border: 1px solid rgba(148, 163, 184, 0.2);
  box-shadow: 0 30px 70px rgba(2, 6, 23, 0.45);
  overflow: hidden;
  backdrop-filter: blur(12px);
  transform: translateY(10px) rotate(-1deg);
}
.mock-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
}
.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}
.red {
  background: #f87171;
}
.yellow {
  background: #fbbf24;
}
.green {
  background: #34d399;
}
.mock-address {
  margin-left: 8px;
  font-size: 9.5px;
  color: rgba(148, 163, 184, 0.6);
  background: rgba(15, 23, 42, 0.7);
  border-radius: 5px;
  padding: 2px 10px;
}
.mock-body {
  display: flex;
  min-height: 190px;
}
.mock-side {
  width: 96px;
  padding: 12px 10px;
  border-right: 1px solid rgba(148, 163, 184, 0.1);
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.mock-side-title {
  height: 6px;
  width: 46px;
  border-radius: 3px;
  background: rgba(148, 163, 184, 0.2);
  margin-bottom: 4px;
}
.mock-side-item {
  height: 14px;
  border-radius: 4px;
  background: rgba(148, 163, 184, 0.1);
}
.mock-side-item.active {
  background: rgba(56, 189, 248, 0.28);
}
.mock-side-item.short {
  width: 70%;
}
.mock-content {
  flex: 1;
  padding: 12px 14px;
}
.mock-search {
  height: 24px;
  border-radius: 6px;
  background: rgba(148, 163, 184, 0.1);
  margin-bottom: 10px;
}
.mock-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
}
.mock-cards.second {
  margin-top: 6px;
  grid-template-columns: repeat(2, 1fr);
}
.mock-card {
  height: 40px;
  border-radius: 6px;
  background: rgba(148, 163, 184, 0.09);
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 6px;
}
.mock-card i {
  width: 11px;
  height: 11px;
  border-radius: 3px;
  background: rgba(56, 189, 248, 0.35);
}
.mock-card b {
  width: 50%;
  height: 5px;
  border-radius: 3px;
  background: rgba(226, 232, 240, 0.18);
}
.visual-foot {
  position: relative;
  z-index: 1;
  margin: 18px 0 0;
  font-size: 10px;
  letter-spacing: 1px;
  color: rgba(148, 163, 184, 0.45);
}

.login-form-side {
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 34px 44px 22px;
  background: #fff;
}
.back-home {
  align-self: flex-end;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #94a3b8;
  transition: color 0.18s ease;
}
.back-home:hover {
  color: var(--accent);
}
.form-wrap {
  width: 100%;
  max-width: 368px;
  margin: auto;
  padding: 20px 0;
}
.mobile-brand {
  display: none;
  align-items: center;
  gap: 8px;
  margin-bottom: 24px;
  font-size: 20px;
  font-weight: 800;
}
.mobile-brand .brand-mark {
  width: 34px;
  height: 34px;
  font-size: 14px;
}
.form-wrap h2 {
  margin: 0;
  font-size: 28px;
  letter-spacing: -0.8px;
  font-weight: 800;
  color: #0f172a;
}
.form-wrap .sub {
  margin: 7px 0 24px;
  font-size: 13px;
  color: #94a3b8;
}
.login-alert {
  margin-bottom: 16px;
  border-radius: 10px;
}
:deep(.el-form-item__label) {
  font-weight: 600;
  color: #475467;
  padding-bottom: 6px;
}
:deep(.el-input__wrapper) {
  border-radius: 11px;
  padding: 3px 13px;
  box-shadow: 0 0 0 1px #e2e8f0 inset;
}
:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 38%, transparent);
}
:deep(.el-input__inner) {
  height: 42px;
}
.login-btn {
  width: 100%;
  height: 47px;
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 9px;
  border: 0;
  border-radius: 12px;
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 0.5px;
  cursor: pointer;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  box-shadow: 0 12px 28px color-mix(in srgb, var(--accent) 32%, transparent);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.login-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 16px 32px color-mix(in srgb, var(--accent) 38%, transparent);
}
.login-btn:disabled {
  opacity: 0.7;
  cursor: wait;
}
.login-btn i {
  font-size: 12px;
}
.form-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 18px;
  font-size: 11.5px;
  color: #a3aebd;
}
.form-meta a {
  color: var(--accent);
}
.form-meta i {
  margin-right: 4px;
}
.login-tip {
  margin-top: 26px;
  padding: 11px 13px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid #eef2f7;
  color: #94a3b8;
  font-size: 11.5px;
  line-height: 1.6;
}
.login-tip i {
  margin-right: 5px;
  color: #cbd5e1;
}
.form-foot {
  text-align: center;
  font-size: 10.5px;
  color: #cbd5e1;
}
@media (max-width: 1100px) {
  .login-visual {
    width: 50%;
    padding: 28px 32px;
  }
  .visual-copy h1 {
    font-size: 34px;
  }
  .mock-window {
    width: 100%;
  }
}
@media (max-width: 860px) {
  .login-visual {
    display: none;
  }
  .login-form-side {
    padding: 24px 22px 18px;
  }
  .mobile-brand {
    display: flex;
  }
  .form-wrap h2 {
    font-size: 25px;
  }
  .form-wrap {
    max-width: 400px;
  }
  .back-home {
    align-self: flex-start;
  }
}
</style>
