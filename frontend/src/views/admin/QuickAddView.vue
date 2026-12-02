<template>
  <div class="page quickadd-page">
    <div class="page-head">
      <div>
        <h1>快速添加</h1>
        <p>把浏览器当前网页一键收进 iNav，不用再复制粘贴</p>
      </div>
      <el-button :loading="loading" plain round @click="load">
        <i class="fa-solid fa-rotate" /> 刷新
      </el-button>
    </div>

    <section class="quick-hero">
      <div class="hero-copy">
        <p class="eyebrow"><span class="dot" /> BROWSER BOOKMARKLET</p>
        <h2>看到好网页，<br />点一下书签栏就够了。</h2>
        <p class="hero-desc">
          把下面的按钮拖到浏览器书签栏。以后在任意网页点一下，iNav 就会自动读取标题和网址并保存。
        </p>
      </div>
      <div class="hero-visual">
        <span class="hero-ring ring-a" />
        <span class="hero-ring ring-b" />
        <div class="hero-icon"><i class="fa-solid fa-bookmark" /></div>
        <span class="hero-chip chip-top"><i class="fa-solid fa-link" /> 当前页面</span>
        <span class="hero-chip chip-bottom"><i class="fa-solid fa-check" /> 自动归类</span>
      </div>
    </section>

    <div class="quick-grid">
      <section class="panel tool-panel">
        <div class="panel-head">
          <div>
            <h2><i class="fa-solid fa-bolt" /> 书签栏小工具</h2>
            <p class="sub">拖动按钮，不要点击；也可以复制下方 JavaScript 手动新增书签</p>
          </div>
          <span class="status-chip" :class="{ ready: token }">
            <i :class="token ? 'fa-solid fa-circle-check' : 'fa-solid fa-circle-notch fa-spin'" />
            {{ token ? '已就绪' : '加载中' }}
          </span>
        </div>
        <div class="panel-body">
          <div class="bookmarklet-area">
            <a
              class="bookmarklet-btn"
              :href="bookmarklet"
              draggable="true"
              @click.prevent="onBookmarkletClick"
            >
              <span class="bm-icon"><i class="fa-solid fa-bookmark" /></span>
              <span class="bm-text">
                <strong>添加到 iNav</strong>
                <em>拖我到书签栏</em>
              </span>
              <i class="fa-solid fa-grip-vertical bm-grip" />
            </a>
            <p class="bm-tip">
              <i class="fa-solid fa-hand-pointer" />
              按住按钮拖到 Chrome / Edge / Firefox 的书签栏即可
            </p>
          </div>

          <div class="token-block">
            <div class="block-label-row">
              <span class="block-label">访问令牌</span>
              <span class="token-state" v-if="tokenInfo?.last_used_at">
                最近使用：{{ formatDate(tokenInfo.last_used_at, true) }}
              </span>
            </div>
            <div class="token-row">
              <code class="token-value">{{ showToken ? token : maskedToken }}</code>
              <el-button text circle :title="showToken ? '隐藏令牌' : '显示令牌'" @click="showToken = !showToken">
                <i :class="showToken ? 'fa-solid fa-eye-slash' : 'fa-solid fa-eye'" />
              </el-button>
              <el-button text circle title="复制令牌" @click="copyText(token)">
                <i class="fa-solid fa-copy" />
              </el-button>
              <el-button text circle type="danger" title="重新生成令牌" @click="rotateToken">
                <i class="fa-solid fa-arrows-rotate" />
              </el-button>
            </div>
            <p class="block-tip">
              令牌等同于「添加书签」权限。请勿公开分享；如果泄露，点击右侧按钮重新生成，旧书签工具会立即失效。
            </p>
          </div>

          <div class="code-block">
            <div class="code-head">
              <span><i class="fa-solid fa-code" /> 等价 JavaScript</span>
              <button type="button" @click="copyText(bookmarklet)">
                <i class="fa-solid fa-copy" /> 复制代码
              </button>
            </div>
            <textarea :value="bookmarklet" readonly spellcheck="false" aria-label="快速添加 JavaScript 代码" />
          </div>
        </div>
      </section>

      <section class="panel default-panel">
        <div class="panel-head">
          <div>
            <h2><i class="fa-solid fa-folder-tree" /> 默认保存分类</h2>
            <p class="sub">快速添加的书签会先放到这个分类</p>
          </div>
        </div>
        <div class="panel-body">
          <el-select
            v-model="defaultCategoryId"
            placeholder="自动选择第一个分类"
            clearable
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="option in flatCategories"
              :key="option.id"
              :label="option.label"
              :value="option.id"
            />
          </el-select>
          <p class="block-tip category-tip">
            不选择时，会自动使用权重最高的一个一级分类；如果还没有分类，会创建一个「未分类」。
          </p>

          <div class="ai-switch">
            <div class="ai-switch-text">
              <strong>
                <i class="fa-solid fa-wand-magic-sparkles" /> 使用 AI 自动归类
              </strong>
              <span v-if="aiStatus.configured">
                添加时让模型推荐分类，失败或超时会自动回落到上面的默认分类。
              </span>
              <span v-else class="ai-off">
                未配置 AI{{ aiStatus.message ? `：${aiStatus.message}` : '' }}，此项不生效。
              </span>
            </div>
            <el-switch v-model="quickAddAi" :disabled="!aiStatus.configured" />
          </div>

          <el-button
            type="primary"
            round
            class="save-category"
            :loading="savingCategory"
            @click="saveDefaultCategory"
          >
            保存设置
          </el-button>

          <div class="token-info">
            <div class="info-row">
              <span>令牌创建时间</span>
              <strong>{{ tokenInfo?.created_at ? formatDate(tokenInfo.created_at, true) : '—' }}</strong>
            </div>
            <div class="info-row">
              <span>最近使用</span>
              <strong>{{ tokenInfo?.last_used_at ? formatDate(tokenInfo.last_used_at, true) : '尚未使用' }}</strong>
            </div>
            <div class="info-row">
              <span>预计保存到</span>
              <strong>{{ selectedCategoryName || '自动选择' }}</strong>
            </div>
          </div>
        </div>
      </section>
    </div>

    <section class="panel steps-panel">
      <div class="panel-head">
        <div>
          <h2><i class="fa-regular fa-circle-question" /> 使用步骤</h2>
          <p class="sub">一次配置，长期使用</p>
        </div>
      </div>
      <div class="steps-grid">
        <div class="step-item">
          <span class="step-index">01</span>
          <div>
            <strong>拖到书签栏</strong>
            <p>把绿色按钮拖到浏览器书签栏，命名随意，建议叫「添加到 iNav」。</p>
          </div>
        </div>
        <div class="step-item">
          <span class="step-index">02</span>
          <div>
            <strong>在网页上点一下</strong>
            <p>打开想收藏的网页，点击书签栏按钮，iNav 会自动读取标题和网址。</p>
          </div>
        </div>
        <div class="step-item">
          <span class="step-index">03</span>
          <div>
            <strong>稍后整理</strong>
            <p>书签会先进入默认分类，之后可以在「链接管理」中改分类、权重或设为私密。</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { aiApi, categoryApi, quickAddApi, settingApi, errorMessage } from '@/api'
import { formatDate } from '@/utils/format'

const loading = ref(true)
const savingCategory = ref(false)
const token = ref('')
const tokenInfo = ref(null)
const showToken = ref(false)
const categories = ref([])
const defaultCategoryId = ref(null)
const quickAddAi = ref(true)
const aiStatus = ref({ configured: false, message: '' })

const flatCategories = computed(() => {
  const result = []
  for (const root of categories.value.filter((item) => !item.parent_id)) {
    result.push({ id: root.id, label: root.name })
    for (const child of categories.value.filter((item) => item.parent_id === root.id)) {
      result.push({ id: child.id, label: `　└ ${child.name}` })
    }
  }
  return result
})

const selectedCategoryName = computed(
  () => flatCategories.value.find((item) => item.id === defaultCategoryId.value)?.label?.trim() || ''
)

const maskedToken = computed(() => {
  if (!token.value) return '—'
  return `${token.value.slice(0, 6)}${'•'.repeat(18)}${token.value.slice(-4)}`
})

const bookmarklet = computed(() => {
  if (!token.value || typeof window === 'undefined') return 'javascript:void(0)'
  const origin = window.location.origin
  const encodedToken = encodeURIComponent(token.value)
  const quickUrl = `${origin}/quick-add#token=${encodedToken}&url=`
  return (
    "javascript:(function(){var u=encodeURIComponent(location.href)," +
    "t=encodeURIComponent(document.title)," +
    `w=window.open('${quickUrl}'+u+'&title='+t+'&_='+Date.now(),'inav_quick_add',` +
    "'width=460,height=440,resizable=yes,scrollbars=yes');" +
    `if(!w){location.href='${quickUrl}'+u+'&title='+t+'&_='+Date.now()}})()`
  )
})

async function load() {
  loading.value = true
  try {
    const [tokenRes, categoryRes, settingRes, aiRes] = await Promise.allSettled([
      quickAddApi.token(),
      categoryApi.list(),
      settingApi.get(),
      aiApi.status(),
    ])
    if (tokenRes.status === 'fulfilled') {
      tokenInfo.value = tokenRes.value.data
      token.value = tokenRes.value.data.token
    }
    if (categoryRes.status === 'fulfilled') {
      categories.value = categoryRes.value.data.items || []
    }
    if (aiRes.status === 'fulfilled') {
      aiStatus.value = aiRes.value.data
    }
    if (settingRes.status === 'fulfilled') {
      const values = settingRes.value.data.values || {}
      defaultCategoryId.value = values.quick_add_category_id
        ? Number(values.quick_add_category_id)
        : null
      quickAddAi.value = String(values.quick_add_ai ?? 'true').toLowerCase() !== 'false'
    }
    if (tokenRes.status === 'rejected') {
      throw tokenRes.reason
    }
  } catch (err) {
    ElMessage.error(errorMessage(err, '加载快速添加配置失败'))
  } finally {
    loading.value = false
  }
}

function onBookmarkletClick() {
  ElMessage.info('请把按钮拖到浏览器书签栏，而不是直接点击')
}

async function copyText(text) {
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制')
  } catch {
    const textarea = document.createElement('textarea')
    textarea.value = text
    textarea.style.position = 'fixed'
    textarea.style.opacity = '0'
    document.body.appendChild(textarea)
    textarea.select()
    document.execCommand('copy')
    textarea.remove()
    ElMessage.success('已复制')
  }
}

async function saveDefaultCategory() {
  savingCategory.value = true
  try {
    await settingApi.update({
      quick_add_category_id: defaultCategoryId.value ? String(defaultCategoryId.value) : '',
      quick_add_ai: quickAddAi.value ? 'true' : 'false',
    })
    ElMessage.success('设置已保存')
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    savingCategory.value = false
  }
}

async function rotateToken() {
  try {
    await ElMessageBox.confirm(
      '重新生成后，现有的书签栏小工具会立即失效，需要重新拖拽新的按钮。确定继续吗？',
      '重新生成令牌',
      { type: 'warning', confirmButtonText: '重新生成', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    const { data } = await quickAddApi.rotateToken()
    tokenInfo.value = data
    token.value = data.token
    showToken.value = false
    ElMessage.success('令牌已重新生成，请重新拖拽书签按钮')
  } catch (err) {
    ElMessage.error(errorMessage(err, '生成失败'))
  }
}

onMounted(load)
</script>

<style scoped>
.quick-hero {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  overflow: hidden;
  padding: 30px 34px;
  margin-bottom: 16px;
  border-radius: 22px;
  color: #fff;
  background: linear-gradient(120deg, #0b1220 0%, #11243d 55%, #0c4a6e 100%);
  box-shadow: 0 20px 44px rgba(15, 23, 42, 0.18);
}
.quick-hero::before {
  content: '';
  position: absolute;
  inset: 0;
  opacity: 0.18;
  background-image: linear-gradient(rgba(255, 255, 255, 0.24) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.24) 1px, transparent 1px);
  background-size: 46px 46px;
  mask-image: radial-gradient(circle at 72% 40%, #000, transparent 70%);
}
.hero-copy {
  position: relative;
  z-index: 1;
  max-width: 560px;
}
.eyebrow {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0 0 9px;
  font-size: 9.5px;
  font-weight: 700;
  letter-spacing: 2.2px;
  color: rgba(255, 255, 255, 0.55);
}
.dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #34d399;
  box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.14);
}
.hero-copy h2 {
  margin: 0;
  font-size: 28px;
  line-height: 1.3;
  letter-spacing: -0.8px;
  font-weight: 800;
}
.hero-desc {
  margin: 12px 0 0;
  max-width: 480px;
  font-size: 12px;
  line-height: 1.8;
  color: rgba(226, 232, 240, 0.68);
}
.hero-visual {
  position: relative;
  flex: none;
  width: 190px;
  height: 150px;
  display: grid;
  place-items: center;
}
.hero-ring {
  position: absolute;
  border: 1px solid rgba(125, 211, 252, 0.18);
  border-radius: 50%;
}
.ring-a {
  width: 150px;
  height: 150px;
}
.ring-b {
  width: 110px;
  height: 110px;
  border-color: rgba(125, 211, 252, 0.25);
}
.hero-icon {
  position: relative;
  z-index: 1;
  width: 70px;
  height: 70px;
  border-radius: 22px;
  display: grid;
  place-items: center;
  font-size: 28px;
  background: linear-gradient(135deg, #38bdf8, #1e9fff);
  box-shadow: 0 18px 40px rgba(30, 159, 255, 0.38);
  transform: rotate(-7deg);
}
.hero-chip {
  position: absolute;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 9px;
  border-radius: 8px;
  font-size: 9px;
  color: rgba(255, 255, 255, 0.82);
  background: rgba(15, 23, 42, 0.48);
  border: 1px solid rgba(148, 163, 184, 0.2);
  backdrop-filter: blur(8px);
}
.chip-top {
  top: 8px;
  right: 0;
}
.chip-bottom {
  bottom: 6px;
  left: 0;
}
.quick-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(300px, 0.75fr);
  gap: 15px;
  align-items: start;
}
.tool-panel,
.default-panel {
  overflow: hidden;
}
.tool-panel h2 i,
.default-panel h2 i,
.steps-panel h2 i {
  color: var(--accent);
  margin-right: 4px;
}
.status-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  flex: none;
  padding: 4px 9px;
  border-radius: 99px;
  font-size: 10px;
  color: #94a3b8;
  background: #f8fafc;
  border: 1px solid #eef2f7;
}
.status-chip.ready {
  color: #047857;
  background: #ecfdf5;
  border-color: #d1fae5;
}
.bookmarklet-area {
  padding: 6px 0 18px;
}
.bookmarklet-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  border-radius: 15px;
  color: #fff;
  background: linear-gradient(120deg, #0f766e, #10b981);
  box-shadow: 0 12px 28px rgba(16, 185, 129, 0.26);
  cursor: grab;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
  user-select: none;
}
.bookmarklet-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 17px 34px rgba(16, 185, 129, 0.32);
}
.bookmarklet-btn:active {
  cursor: grabbing;
}
.bm-icon {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.18);
  font-size: 16px;
  flex: none;
}
.bm-text {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}
.bm-text strong {
  font-size: 14px;
  font-weight: 700;
}
.bm-text em {
  font-style: normal;
  font-size: 10px;
  color: rgba(255, 255, 255, 0.68);
}
.bm-grip {
  margin-left: auto;
  opacity: 0.5;
}
.bm-tip {
  margin: 10px 0 0;
  font-size: 10.5px;
  color: #94a3b8;
}
.bm-tip i {
  margin-right: 4px;
}
.token-block {
  padding: 16px 0;
  border-top: 1px dashed #eef2f7;
}
.block-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.block-label {
  display: block;
  font-size: 11.5px;
  font-weight: 700;
  color: #475467;
}
.token-state {
  font-size: 9.5px;
  color: #a3aebd;
}
.token-row {
  display: flex;
  align-items: center;
  gap: 2px;
  margin-top: 8px;
  padding: 3px 4px 3px 12px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid #eef2f7;
}
.token-value {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11px;
  color: #475467;
  letter-spacing: 0.3px;
}
.block-tip {
  margin: 7px 0 0;
  font-size: 10.5px;
  line-height: 1.65;
  color: #a3aebd;
}
.code-block {
  margin-top: 4px;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #1e293b;
  background: #0f172a;
}
.code-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: rgba(148, 163, 184, 0.08);
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
  font-size: 10px;
  color: #94a3b8;
}
.code-head i {
  margin-right: 3px;
}
.code-head button {
  border: 0;
  background: transparent;
  color: #7dd3fc;
  font-size: 10px;
  cursor: pointer;
}
.code-head button i {
  margin-right: 3px;
}
.code-block textarea {
  display: block;
  width: 100%;
  height: 96px;
  padding: 11px 12px;
  border: 0;
  outline: none;
  resize: vertical;
  background: transparent;
  color: #cbd5e1;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 10px;
  line-height: 1.65;
  white-space: pre;
  overflow: auto;
  scrollbar-width: thin;
}
.category-tip {
  margin-bottom: 14px;
}
.ai-switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 13px;
  margin-bottom: 14px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px solid #eef2f7;
}
.ai-switch-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.ai-switch-text strong {
  font-size: 11.5px;
  color: #334155;
}
.ai-switch-text strong i {
  color: var(--accent);
  margin-right: 3px;
}
.ai-switch-text span {
  font-size: 10px;
  line-height: 1.5;
  color: #94a3b8;
}
.ai-switch-text .ai-off {
  color: #b45309;
}
.save-category {
  width: 100%;
}
.token-info {
  margin-top: 20px;
  padding-top: 14px;
  border-top: 1px dashed #eef2f7;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.info-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 10.5px;
}
.info-row span {
  color: #a3aebd;
}
.info-row strong {
  color: #475467;
  font-size: 10.5px;
  font-weight: 600;
  text-align: right;
}
.steps-panel {
  margin-top: 15px;
  overflow: hidden;
}
.steps-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0;
}
.step-item {
  display: flex;
  gap: 11px;
  padding: 18px 22px;
}
.step-item + .step-item {
  border-left: 1px solid #f1f5f9;
}
.step-index {
  font-size: 10px;
  font-weight: 800;
  color: var(--accent);
  background: var(--accent-soft);
  border-radius: 7px;
  height: 24px;
  min-width: 28px;
  display: grid;
  place-items: center;
  flex: none;
}
.step-item div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.step-item strong {
  font-size: 11.5px;
  color: #334155;
}
.step-item p {
  margin: 0;
  font-size: 10.5px;
  line-height: 1.7;
  color: #94a3b8;
}
@media (max-width: 1100px) {
  .quick-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .default-panel {
    order: 2;
  }
}
@media (max-width: 820px) {
  .quick-hero {
    padding: 24px 22px;
  }
  .hero-visual {
    display: none;
  }
  .hero-copy h2 {
    font-size: 24px;
  }
  .steps-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .step-item + .step-item {
    border-left: 0;
    border-top: 1px solid #f1f5f9;
  }
}
@media (max-width: 620px) {
  .quick-hero {
    border-radius: 18px;
  }
  .hero-desc {
    font-size: 11.5px;
  }
  .panel-head {
    flex-wrap: wrap;
  }
  .bookmarklet-btn {
    padding: 13px 15px;
  }
}
</style>
