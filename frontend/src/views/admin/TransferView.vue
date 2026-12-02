<template>
  <div class="page transfer-page">
    <div class="page-head">
      <div>
        <h1>导入与导出</h1>
        <p>从浏览器或 OneNav 迁移书签，随时备份你的数据</p>
      </div>
      <el-button plain round @click="$router.push('/admin/links')">
        <i class="fa-solid fa-arrow-left" /> 返回链接管理
      </el-button>
    </div>

    <div class="overview-strip">
      <div class="overview-item">
        <span class="overview-icon blue"><i class="fa-solid fa-bookmark" /></span>
        <div><strong>{{ linkTotal }}</strong><span>现有书签</span></div>
      </div>
      <div class="overview-item">
        <span class="overview-icon green"><i class="fa-solid fa-layer-group" /></span>
        <div><strong>{{ categoryTotal }}</strong><span>现有分类</span></div>
      </div>
      <div class="overview-item">
        <span class="overview-icon amber"><i class="fa-solid fa-file-arrow-down" /></span>
        <div><strong>HTML / JSON</strong><span>支持格式</span></div>
      </div>
      <div class="overview-item">
        <span class="overview-icon violet"><i class="fa-solid fa-shield-halved" /></span>
        <div><strong>自动去重</strong><span>URL 相同则跳过</span></div>
      </div>
    </div>

    <div class="transfer-grid">
      <section class="panel import-panel">
        <div class="panel-head">
          <div>
            <h2><i class="fa-solid fa-file-import" /> 导入书签</h2>
            <p class="sub">上传浏览器导出的书签 HTML，或 iNav / OneNav 的 JSON 备份</p>
          </div>
        </div>
        <div class="panel-body">
          <el-upload
            drag
            :auto-upload="false"
            :show-file-list="false"
            :on-change="handleFile"
            accept=".html,.htm,.json"
            class="upload-zone"
          >
            <div class="upload-inner">
              <span class="upload-icon"><i class="fa-solid fa-cloud-arrow-up" /></span>
              <p class="upload-title">拖拽文件到这里，或 <em>点击选择文件</em></p>
              <p class="upload-sub">支持 .html / .htm / .json，最大 15 MB</p>
            </div>
          </el-upload>

          <div v-if="selectedFile" class="file-card">
            <span class="file-icon" :class="fileKind">
              <i :class="fileKind === 'json' ? 'fa-solid fa-file-code' : 'fa-solid fa-file-lines'" />
            </span>
            <div class="file-info">
              <strong>{{ selectedFile.name }}</strong>
              <span>{{ fileKind.toUpperCase() }} · {{ formatSize(selectedFile.size) }}</span>
            </div>
            <button class="file-remove" type="button" title="移除文件" @click="clearFile">
              <i class="fa-solid fa-xmark" />
            </button>
          </div>

          <div class="import-actions">
            <el-button type="primary" round :loading="importing" :disabled="!selectedFile" @click="startImport">
              <i class="fa-solid fa-file-import" /> 开始导入
            </el-button>
            <span class="import-note"><i class="fa-regular fa-clock" /> 导入过程不会删除现有数据</span>
          </div>

          <el-progress
            v-if="importing"
            :percentage="progress"
            :stroke-width="6"
            class="import-progress"
          />

          <div v-if="result" class="import-result">
            <div class="result-head">
              <span class="result-title"><i class="fa-solid fa-circle-check" /> 导入完成</span>
              <button type="button" @click="result = null"><i class="fa-solid fa-xmark" /></button>
            </div>
            <div class="result-stats">
              <div><strong>{{ result.categories_created }}</strong><span>新建分类</span></div>
              <div><strong>{{ result.links_created }}</strong><span>导入书签</span></div>
              <div><strong>{{ result.links_skipped }}</strong><span>重复跳过</span></div>
            </div>
            <div v-if="result.errors?.length" class="result-errors">
              <p>部分内容未导入：</p>
              <ul>
                <li v-for="(item, index) in result.errors" :key="index">{{ item }}</li>
              </ul>
            </div>
            <div class="result-actions">
              <el-button size="small" round @click="$router.push('/admin/links')">查看书签</el-button>
              <el-button size="small" round @click="$router.push('/admin/categories')">查看分类</el-button>
            </div>
          </div>

          <div class="import-extra">
            <p class="extra-title">导入时会自动处理</p>
            <div class="extra-grid">
              <div class="extra-item">
                <i class="fa-solid fa-folder-tree" />
                <div><strong>分类层级</strong><span>按书签文件夹自动创建分类</span></div>
              </div>
              <div class="extra-item">
                <i class="fa-solid fa-shield-halved" />
                <div><strong>隐私标记</strong><span>保留 OneNav 的私密属性</span></div>
              </div>
              <div class="extra-item">
                <i class="fa-solid fa-arrows-rotate" />
                <div><strong>重复跳过</strong><span>已存在的 URL 不会重复写入</span></div>
              </div>
              <div class="extra-item">
                <i class="fa-solid fa-database" />
                <div><strong>事务写入</strong><span>导入失败时不会留下半份数据</span></div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <div class="side-column">
        <section class="panel export-panel">
          <div class="panel-head">
            <div>
              <h2><i class="fa-solid fa-file-export" /> 导出与备份</h2>
              <p class="sub">建议定期备份，迁移服务器时可直接重新导入</p>
            </div>
          </div>
          <div class="panel-body">
            <button class="export-option" type="button" :disabled="exporting" @click="exportData('json')">
              <span class="export-icon json"><i class="fa-solid fa-file-code" /></span>
              <span class="export-info">
                <strong>导出 JSON</strong>
                <em>包含分类、书签、权重与隐私设置的完整数据</em>
              </span>
              <i class="fa-solid fa-download export-arrow" />
            </button>
            <button class="export-option" type="button" :disabled="exporting" @click="exportData('html')">
              <span class="export-icon html"><i class="fa-solid fa-file-lines" /></span>
              <span class="export-info">
                <strong>导出书签 HTML</strong>
                <em>标准 Netscape 格式，可导入 Chrome / Edge / Firefox</em>
              </span>
              <i class="fa-solid fa-download export-arrow" />
            </button>
            <p class="backup-tip">
              <i class="fa-solid fa-triangle-exclamation" />
              导出文件包含私密书签，请妥善保管。
            </p>
          </div>
        </section>

        <section class="panel guide-panel">
          <div class="panel-head">
            <div>
              <h2><i class="fa-regular fa-circle-question" /> 如何导入？</h2>
            </div>
          </div>
          <div class="panel-body guide-body">
            <div class="guide-step">
              <span class="step-index">01</span>
              <div>
                <strong>浏览器书签</strong>
                <p>Chrome / Edge 打开「书签管理器」→ 右上角菜单 →「导出书签」，得到 HTML 文件后上传。</p>
              </div>
            </div>
            <div class="guide-step">
              <span class="step-index">02</span>
              <div>
                <strong>OneNav 迁移</strong>
                <p>在 OneNav 后台「数据备份」导出 JSON，或直接上传其书签 HTML，分类会自动创建。</p>
              </div>
            </div>
            <div class="guide-step">
              <span class="step-index">03</span>
              <div>
                <strong>去重规则</strong>
                <p>按 URL 判断重复（忽略末尾斜杠），已存在的链接不会重复导入，也不会覆盖现有数据。</p>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { categoryApi, linkApi, transferApi, errorMessage } from '@/api'

const selectedFile = ref(null)
const fileKind = ref('html')
const importing = ref(false)
const exporting = ref(false)
const progress = ref(0)
const result = ref(null)
const linkTotal = ref(0)
const categoryTotal = ref(0)

function handleFile(uploadFile) {
  const raw = uploadFile.raw
  if (!raw) return
  const name = raw.name.toLowerCase()
  if (!name.endsWith('.html') && !name.endsWith('.htm') && !name.endsWith('.json')) {
    ElMessage.warning('只支持 .html、.htm 或 .json 文件')
    return
  }
  if (raw.size > 15 * 1024 * 1024) {
    ElMessage.warning('文件不能超过 15MB')
    return
  }
  selectedFile.value = raw
  fileKind.value = name.endsWith('.json') ? 'json' : 'html'
  result.value = null
}

function clearFile() {
  selectedFile.value = null
  result.value = null
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

async function startImport() {
  if (!selectedFile.value || importing.value) return
  importing.value = true
  progress.value = 0
  result.value = null
  try {
    const { data } = await transferApi.importFile(selectedFile.value, (event) => {
      if (event.total) progress.value = Math.min(99, Math.round((event.loaded / event.total) * 100))
    })
    progress.value = 100
    result.value = data
    selectedFile.value = null
    ElMessage.success(`导入完成：新增 ${data.links_created} 个书签`)
    await loadOverview()
  } catch (err) {
    ElMessage.error(errorMessage(err, '导入失败'))
  } finally {
    importing.value = false
    window.setTimeout(() => {
      progress.value = 0
    }, 1200)
  }
}

async function exportData(format) {
  exporting.value = true
  try {
    const { data } = await transferApi.exportFile(format)
    const url = URL.createObjectURL(data)
    const link = document.createElement('a')
    const stamp = new Date().toISOString().slice(0, 10)
    link.href = url
    link.download = `inav-bookmarks-${stamp}.${format === 'html' ? 'html' : 'json'}`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    ElMessage.success('导出文件已开始下载')
  } catch (err) {
    ElMessage.error(errorMessage(err, '导出失败'))
  } finally {
    exporting.value = false
  }
}

async function loadOverview() {
  try {
    const [categoryRes, linkRes] = await Promise.all([
      categoryApi.list(),
      linkApi.list({ page: 1, page_size: 1 }),
    ])
    categoryTotal.value = categoryRes.data.items?.length || 0
    linkTotal.value = linkRes.data.total || 0
  } catch {
    /* overview is non-critical */
  }
}

onMounted(loadOverview)
</script>

<style scoped>
.overview-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 13px;
  margin-bottom: 16px;
}
.overview-item {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 14px 16px;
  background: #fff;
  border: 1px solid #e8edf4;
  border-radius: 14px;
}
.overview-icon {
  width: 36px;
  height: 36px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  font-size: 13px;
}
.overview-icon.blue {
  background: #e0f2fe;
  color: #0284c7;
}
.overview-icon.green {
  background: #d1fae5;
  color: #059669;
}
.overview-icon.amber {
  background: #fef3c7;
  color: #d97706;
}
.overview-icon.violet {
  background: #ede9fe;
  color: #7c3aed;
}
.overview-item div {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}
.overview-item strong {
  font-size: 17px;
  font-weight: 800;
  color: #0f172a;
}
.overview-item span {
  font-size: 10px;
  color: #94a3b8;
}
.transfer-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(320px, 0.85fr);
  gap: 15px;
  align-items: start;
}
.import-panel h2 i,
.export-panel h2 i,
.guide-panel h2 i {
  color: var(--accent);
  margin-right: 4px;
}
.upload-zone :deep(.el-upload-dragger) {
  border: 1.5px dashed #d7e0eb;
  border-radius: 14px;
  background: #f8fafc;
  padding: 30px 20px;
  transition: all 0.18s ease;
}
.upload-zone :deep(.el-upload-dragger:hover) {
  border-color: var(--accent);
  background: var(--accent-soft);
}
.upload-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}
.upload-icon {
  width: 48px;
  height: 48px;
  border-radius: 15px;
  display: grid;
  place-items: center;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 20px;
  margin-bottom: 5px;
}
.upload-title {
  margin: 0;
  font-size: 13px;
  color: #475467;
}
.upload-title em {
  font-style: normal;
  color: var(--accent);
  font-weight: 600;
}
.upload-sub {
  margin: 0;
  font-size: 10.5px;
  color: #a3aebd;
}
.file-card {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-top: 14px;
  padding: 11px 14px;
  border-radius: 11px;
  border: 1px solid #e6ebf2;
  background: #fff;
}
.file-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 15px;
  background: #fff7ed;
  color: #ea580c;
}
.file-icon.json {
  background: #eff6ff;
  color: #2563eb;
}
.file-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}
.file-info strong {
  font-size: 12px;
  color: #334155;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-info span {
  font-size: 10px;
  color: #a3aebd;
}
.file-remove {
  width: 26px;
  height: 26px;
  border: 0;
  border-radius: 50%;
  background: #f1f5f9;
  color: #94a3b8;
  cursor: pointer;
  font-size: 10px;
}
.file-remove:hover {
  background: #fee2e2;
  color: #ef4444;
}
.import-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 16px;
  flex-wrap: wrap;
}
.import-actions i {
  margin-right: 3px;
}
.import-note {
  font-size: 10.5px;
  color: #a3aebd;
}
.import-progress {
  margin-top: 16px;
}
.import-result {
  margin-top: 18px;
  border: 1px solid #bbf7d0;
  background: #f0fdf4;
  border-radius: 13px;
  padding: 14px 16px;
}
.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.result-title {
  font-size: 12.5px;
  font-weight: 700;
  color: #15803d;
}
.result-title i {
  margin-right: 4px;
}
.result-head button {
  border: 0;
  background: transparent;
  color: #86a98f;
  cursor: pointer;
}
.result-stats {
  display: flex;
  gap: 30px;
  margin-top: 10px;
}
.result-stats div {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}
.result-stats strong {
  font-size: 20px;
  font-weight: 800;
  color: #166534;
}
.result-stats span {
  font-size: 9.5px;
  color: #6b9c78;
}
.result-errors {
  margin-top: 10px;
  border-top: 1px dashed #bbf7d0;
  padding-top: 8px;
  font-size: 10.5px;
  color: #92400e;
}
.result-errors p {
  margin: 0 0 3px;
  font-weight: 600;
}
.result-errors ul {
  margin: 0;
  padding-left: 16px;
  max-height: 100px;
  overflow-y: auto;
}
.result-actions {
  margin-top: 12px;
}
.import-extra {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px dashed #e8eef6;
}
.extra-title {
  margin: 0 0 10px;
  font-size: 11px;
  font-weight: 600;
  color: #64748b;
}
.extra-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
.extra-item {
  display: flex;
  gap: 9px;
  padding: 10px 12px;
  border-radius: 9px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
}
.extra-item > i {
  color: var(--accent);
  font-size: 12px;
  margin-top: 2px;
}
.extra-item div {
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}
.extra-item strong {
  font-size: 10.5px;
  color: #475467;
}
.extra-item span {
  font-size: 9.5px;
  color: #a3aebd;
}
.side-column {
  display: flex;
  flex-direction: column;
  gap: 15px;
}
.export-option {
  display: flex;
  align-items: center;
  gap: 11px;
  width: 100%;
  padding: 13px 14px;
  margin-bottom: 9px;
  border: 1px solid #e8edf4;
  border-radius: 12px;
  background: #fbfcfe;
  cursor: pointer;
  text-align: left;
  transition: all 0.17s ease;
}
.export-option:hover {
  border-color: color-mix(in srgb, var(--accent) 35%, #fff);
  background: var(--accent-soft);
  transform: translateY(-1px);
}
.export-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 14px;
  flex: none;
}
.export-icon.json {
  background: #eff6ff;
  color: #2563eb;
}
.export-icon.html {
  background: #fff7ed;
  color: #ea580c;
}
.export-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}
.export-info strong {
  font-size: 12px;
  color: #334155;
}
.export-info em {
  font-style: normal;
  font-size: 10px;
  color: #a3aebd;
}
.export-arrow {
  font-size: 11px;
  color: #c2ccd9;
}
.backup-tip {
  margin: 6px 0 0;
  font-size: 10.5px;
  color: #b45309;
  line-height: 1.6;
}
.backup-tip i {
  margin-right: 3px;
}
.guide-body {
  padding-top: 14px;
}
.guide-step {
  display: flex;
  gap: 11px;
  padding: 9px 0;
}
.guide-step + .guide-step {
  border-top: 1px dashed #eef2f7;
}
.step-index {
  font-size: 10px;
  font-weight: 800;
  color: var(--accent);
  background: var(--accent-soft);
  border-radius: 7px;
  height: 22px;
  min-width: 26px;
  display: grid;
  place-items: center;
  flex: none;
}
.guide-step div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.guide-step strong {
  font-size: 11.5px;
  color: #334155;
}
.guide-step p {
  margin: 0;
  font-size: 10.5px;
  color: #94a3b8;
  line-height: 1.65;
}
@media (max-width: 1100px) {
  .transfer-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .side-column {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: start;
  }
}
@media (max-width: 760px) {
  .overview-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .side-column {
    grid-template-columns: minmax(0, 1fr);
  }
  .result-stats {
    gap: 20px;
  }
}
</style>
