<template>
  <el-drawer
    v-model="visible"
    :title="link ? '编辑链接' : '添加链接'"
    :size="drawerSize"
    append-to-body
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
        <el-button round @click="visible = false">取消</el-button>
        <el-button type="primary" round :loading="saving" @click="save">
          {{ link ? '保存修改' : '添加链接' }}
        </el-button>
      </div>
    </template>
  </el-drawer>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import FaviconImg from '@/components/FaviconImg.vue'
import { linkApi, aiApi, errorMessage } from '@/api'
import { hostOf } from '@/utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  link: { type: Object, default: null },
  categories: { type: Array, default: () => [] },
  defaultCategoryId: { type: Number, default: null },
})
const emit = defineEmits(['update:modelValue', 'saved'])

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})

const formRef = ref(null)
const saving = ref(false)
const fetching = ref(false)
const aiPicking = ref(false)
const drawerSize = window.innerWidth < 700 ? '100%' : '580px'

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

const flatCategories = computed(() => {
  const result = []
  const roots = props.categories.filter((item) => !item.parent_id)
  for (const root of roots) {
    result.push({ id: root.id, label: root.name })
    for (const child of props.categories.filter((item) => item.parent_id === root.id)) {
      result.push({ id: child.id, label: `　└ ${child.name}` })
    }
  }
  return result
})

function fillForm(link) {
  if (link) {
    Object.assign(form, {
      title: link.title || '',
      url: link.url || '',
      standby_url: link.standby_url || '',
      icon: link.icon || '',
      description: link.description || '',
      category_id: link.category_id ?? null,
      weight: link.weight || 0,
      is_private: Boolean(link.is_private),
      is_top: Boolean(link.is_top),
    })
    return
  }
  Object.assign(form, {
    title: '',
    url: '',
    standby_url: '',
    icon: '',
    description: '',
    category_id: props.defaultCategoryId ?? flatCategories.value[0]?.id ?? null,
    weight: 0,
    is_private: false,
    is_top: false,
  })
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) fillForm(props.link)
  },
  { immediate: true }
)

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
    form.icon = data.icon || ''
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
    if (props.link) {
      await linkApi.update(props.link.id, payload)
      ElMessage.success('链接已更新')
    } else {
      await linkApi.create(payload)
      ElMessage.success('链接已添加')
    }
    visible.value = false
    emit('saved')
  } catch (err) {
    ElMessage.error(errorMessage(err, '保存失败'))
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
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
@media (max-width: 720px) {
  .form-grid,
  .switch-grid {
    grid-template-columns: 1fr;
  }
}
</style>
