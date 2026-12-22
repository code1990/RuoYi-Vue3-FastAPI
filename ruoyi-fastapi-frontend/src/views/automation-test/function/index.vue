<template>
  <div class="app-container function-page">
    <div class="function-layout">
      <aside class="tree-panel">
        <div class="panel-title">函数分类</div>
        <el-input v-model="treeKeyword" size="small" clearable placeholder="搜索目录" class="tree-search" />
        <el-tree
          ref="treeRef"
          v-loading="treeLoading"
          :data="treeData"
          node-key="id"
          default-expand-all
          highlight-current
          :expand-on-click-node="false"
          :filter-node-method="filterNode"
          class="function-tree"
          @node-click="handleNodeClick"
        >
          <template #default="{ data }">
            <span class="tree-node">
              <span class="tree-name">{{ data.name }}</span>
              <el-tag size="small" type="info" round>{{ data.count }}</el-tag>
            </span>
          </template>
        </el-tree>
        <el-button class="smoke-btn" type="primary" plain v-hasPermi="['autotest:function:list']" @click="handleGenerateSmoke">
          生成冒烟测试
        </el-button>
      </aside>

      <section class="content-panel">
        <el-form :inline="true" :model="query" class="query-form">
          <el-form-item label="函数名称">
            <el-input v-model="query.cusName" clearable placeholder="请输入函数名称" @keyup.enter="handleQuery" />
          </el-form-item>
          <el-form-item label="函数类型">
            <el-select v-model="query.cusType" clearable placeholder="全部类型" style="width: 150px">
              <el-option v-for="item in cusTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleQuery">查询</el-button>
            <el-button @click="resetQuery">重置</el-button>
          </el-form-item>
        </el-form>

        <div class="toolbar">
          <el-button type="primary" icon="Plus" v-hasPermi="['autotest:function:add']" @click="openAdd">新增</el-button>
          <el-button v-hasPermi="['autotest:function:tag']" :disabled="!selectedIds.length" @click="openTagDialog">设置标签</el-button>
          <el-button type="danger" plain v-hasPermi="['autotest:function:remove']" :disabled="!selectedIds.length" @click="handleBatchDelete">删除</el-button>
          <el-button type="primary" plain v-hasPermi="['autotest:function:ai']" @click="openAiDialog">AI生成</el-button>
          <span v-if="selectedIds.length" class="selected-tip">已选 {{ selectedIds.length }} 项</span>
        </div>

        <el-table
          ref="tableRef"
          v-loading="loading"
          :data="rows"
          border
          class="function-table"
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="50" align="center" />
          <el-table-column type="index" label="序号" width="70" align="center" :index="indexMethod" />
          <el-table-column prop="cusName" label="函数名称" min-width="160" show-overflow-tooltip />
          <el-table-column prop="cusNameZh" label="函数中文名称" min-width="160" show-overflow-tooltip />
          <el-table-column label="函数类型" width="110" align="center">
            <template #default="{ row }">{{ optionLabel(cusTypeOptions, row.cusType) }}</template>
          </el-table-column>
          <el-table-column prop="cusDesc" label="函数描述" min-width="200" show-overflow-tooltip />
          <el-table-column prop="funcPath" label="函数路径" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">{{ row.funcPath || row.pkname || '-' }}</template>
          </el-table-column>
          <el-table-column label="标签" min-width="150">
            <template #default="{ row }">
              <el-tag v-for="tag in row.tags || []" :key="tag" size="small" class="tag-item">{{ tag }}</el-tag>
              <span v-if="!(row.tags || []).length">-</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link type="primary" v-hasPermi="['autotest:function:edit']" @click="openEdit(row)">编辑</el-button>
              <el-button link type="primary" v-hasPermi="['autotest:function:copy']" @click="handleCopy(row)">复制</el-button>
              <el-button link type="danger" v-hasPermi="['autotest:function:remove']" @click="handleDelete(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <pagination
          v-show="total > 0"
          v-model:page="query.pageNum"
          v-model:limit="query.pageSize"
          :total="total"
          @pagination="load"
        />
      </section>
    </div>

    <el-drawer v-model="formVisible" :title="form.id ? '编辑函数' : '新增函数'" size="960px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" class="function-form">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="函数名称" prop="cusName">
              <el-input v-model="form.cusName" maxlength="200" placeholder="请输入函数名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="函数中文名" prop="cusNameZh">
              <el-input v-model="form.cusNameZh" maxlength="500" placeholder="请输入函数中文名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属目录" prop="cusNode">
              <el-tree-select
                v-model="form.cusNode"
                :data="treeData"
                :props="{ label: 'name', children: 'children' }"
                node-key="id"
                check-strictly
                default-expand-all
                :render-after-expand="false"
                placeholder="请选择函数目录"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="函数类型" prop="cusType">
              <el-select v-model="form.cusType" style="width: 100%">
                <el-option v-for="item in cusTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="功能类型">
              <el-select v-model="form.funcType" clearable style="width: 100%">
                <el-option v-for="item in funcTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="编码类型">
              <el-select v-model="form.cusLanguageType" style="width: 100%">
                <el-option v-for="item in languageOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="函数阶段">
              <el-select v-model="form.cusStage" style="width: 100%">
                <el-option v-for="item in stageOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="是否步骤">
              <el-select v-model="form.cusIsStep" style="width: 100%">
                <el-option label="是" value="1" />
                <el-option label="否" value="0" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="业务系统">
              <el-input v-model="form.systemName" maxlength="200" placeholder="请输入业务系统" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="函数描述">
              <el-input v-model="form.cusDesc" type="textarea" :rows="3" placeholder="请输入函数描述" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="函数体">
              <el-input v-model="form.cusCodeBlock" type="textarea" :rows="12" class="code-input" spellcheck="false" placeholder="请输入函数代码" />
            </el-form-item>
          </el-col>
        </el-row>

        <div class="param-section">
          <div class="param-header">
            <span class="param-title">参数配置</span>
            <div>
              <el-button size="small" @click="addParam('in')">新增入参</el-button>
              <el-button size="small" @click="addParam('out')">新增出参</el-button>
            </div>
          </div>
          <el-tabs v-model="paramTab">
            <el-tab-pane label="入参" name="in" />
            <el-tab-pane label="出参" name="out" />
          </el-tabs>
          <el-table :data="currentParams" border size="small">
            <el-table-column label="参数名" min-width="130">
              <template #default="{ row }"><el-input v-model="row.cusParaName" size="small" placeholder="参数名" /></template>
            </el-table-column>
            <el-table-column label="参数中文名" min-width="130">
              <template #default="{ row }"><el-input v-model="row.cusParaNameZh" size="small" placeholder="中文名" /></template>
            </el-table-column>
            <el-table-column label="数据类型" width="120">
              <template #default="{ row }">
                <el-select v-model="row.cusParaType" size="small">
                  <el-option v-for="item in paramTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="排序" width="80">
              <template #default="{ row }"><el-input-number v-model="row.cusParaSort" size="small" :min="1" :controls="false" style="width: 100%" /></template>
            </el-table-column>
            <el-table-column label="说明" min-width="130">
              <template #default="{ row }"><el-input v-model="row.cusParaDesc" size="small" placeholder="说明" /></template>
            </el-table-column>
            <el-table-column label="必填" width="90">
              <template #default="{ row }">
                <el-select v-model="row.cusParaRequired" size="small">
                  <el-option label="是" :value="1" />
                  <el-option label="否" :value="0" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="控件类型" width="120">
              <template #default="{ row }">
                <el-select v-model="row.cusControlType" size="small">
                  <el-option v-for="item in controlTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="默认值" min-width="120">
              <template #default="{ row }"><el-input v-model="row.cusParaDefaultValue" size="small" placeholder="默认值" /></template>
            </el-table-column>
            <el-table-column label="操作" width="70" align="center">
              <template #default="{ row }">
                <el-button link type="danger" size="small" @click="removeParam(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveFunction">保存</el-button>
      </template>
    </el-drawer>

    <el-dialog v-model="tagVisible" title="设置标签" width="520px">
      <el-form label-width="80px">
        <el-form-item label="已选函数">
          <span>{{ selectedIds.length }} 个</span>
        </el-form-item>
        <el-form-item label="标签">
          <el-select v-model="tagNames" multiple filterable allow-create default-first-option placeholder="输入标签后回车" style="width: 100%">
            <el-option v-for="tag in tagNames" :key="tag" :label="tag" :value="tag" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="tagVisible = false">取消</el-button>
        <el-button type="primary" @click="saveTags">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="aiVisible" title="AI生成函数" width="720px">
      <el-alert type="info" :closable="false" title="AI 生成为占位接口，生成结果仅作为候选内容，需人工确认后再保存。" class="ai-alert" />
      <el-form label-width="100px">
        <el-form-item label="函数名称">
          <el-input v-model="aiForm.cusName" placeholder="输入函数名称，如 login_check" />
        </el-form-item>
        <el-form-item label="函数中文名">
          <el-input v-model="aiForm.cusNameZh" placeholder="输入函数中文名" />
        </el-form-item>
        <el-form-item label="函数描述">
          <el-input v-model="aiForm.cusDesc" type="textarea" :rows="2" placeholder="描述函数用途" />
        </el-form-item>
        <el-form-item label="编码类型">
          <el-select v-model="aiForm.languageType" style="width: 200px">
            <el-option v-for="item in languageOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="生成要求">
          <el-input v-model="aiForm.prompt" type="textarea" :rows="3" placeholder="补充生成要求（占位）" />
        </el-form-item>
      </el-form>
      <el-form-item v-if="aiResult" label="生成结果">
        <el-input v-model="aiResult" type="textarea" :rows="10" class="code-input" readonly />
      </el-form-item>
      <template #footer>
        <el-button @click="aiVisible = false">关闭</el-button>
        <el-button type="primary" plain :loading="aiLoading" @click="handleAiGenerate">生成</el-button>
        <el-button type="primary" :disabled="!aiResult" @click="applyAiResult">填入新增表单</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestFunction">
import { computed, nextTick, ref, watch } from 'vue'
import {
  addAutoTestFunction,
  aiGenerateAutoTestFunction,
  copyAutoTestFunction,
  delAutoTestFunction,
  generateAutoTestSmoke,
  getAutoTestFunction,
  listAutoTestFunctionTree,
  listAutoTestFunctions,
  setAutoTestFunctionTags,
  updateAutoTestFunction
} from '@/api/autotest/function'

const { proxy } = getCurrentInstance()

const cusTypeOptions = [
  { label: '公共函数', value: 1 },
  { label: '业务函数', value: 2 },
  { label: '步骤函数', value: 3 }
]
const funcTypeOptions = [
  { label: '通用', value: 'common' },
  { label: '业务', value: 'business' },
  { label: '步骤', value: 'step' },
  { label: '工具', value: 'tool' }
]
const languageOptions = [
  { label: 'Python', value: 1 },
  { label: 'Java', value: 2 },
  { label: 'JavaScript', value: 3 },
  { label: 'Shell', value: 4 },
  { label: 'SQL', value: 5 }
]
const stageOptions = [
  { label: '调试', value: 'debug' },
  { label: '正式', value: 'formal' }
]
const paramTypeOptions = ['string', 'int', 'long', 'decimal', 'boolean', 'date', 'datetime', 'list', 'json', 'object'].map(value => ({
  label: value,
  value
}))
const controlTypeOptions = [
  { label: '输入框', value: 'input' },
  { label: '文本域', value: 'textarea' },
  { label: '下拉框', value: 'select' },
  { label: '数字框', value: 'number' },
  { label: '开关', value: 'switch' },
  { label: '日期', value: 'date' },
  { label: '代码', value: 'code' }
]

const treeRef = ref()
const tableRef = ref()
const formRef = ref()
const treeLoading = ref(false)
const treeKeyword = ref('')
const treeData = ref([])
const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const total = ref(0)
const selectedIds = ref([])
const selectedRows = ref([])
const query = reactive({ pageNum: 1, pageSize: 15, cusName: undefined, cusType: undefined, cusNode: undefined })

const formVisible = ref(false)
const form = reactive({})
const paramTab = ref('in')
const rules = {
  cusName: [{ required: true, message: '函数名称不能为空', trigger: 'blur' }],
  cusNode: [{ required: true, message: '请选择函数目录', trigger: 'change' }],
  cusType: [{ required: true, message: '请选择函数类型', trigger: 'change' }]
}
const currentParams = computed(() =>
  (form.params || []).filter(item => (item.cusParaIoType || 'in').toLowerCase() === paramTab.value)
)

const tagVisible = ref(false)
const tagNames = ref([])
const aiVisible = ref(false)
const aiLoading = ref(false)
const aiResult = ref('')
const aiForm = reactive({ cusName: '', cusNameZh: '', cusDesc: '', prompt: '', languageType: 1 })

function optionLabel(options, value) {
  const matched = options.find(item => item.value === value)
  return matched ? matched.label : value ?? '-'
}

function filterNode(value, data) {
  if (!value) return true
  return (data.name || '').toLowerCase().includes(value.toLowerCase())
}

watch(treeKeyword, value => treeRef.value?.filter(value))

function indexMethod(index) {
  return (query.pageNum - 1) * query.pageSize + index + 1
}

function loadTree() {
  treeLoading.value = true
  listAutoTestFunctionTree()
    .then(res => {
      treeData.value = res.data || []
    })
    .finally(() => {
      treeLoading.value = false
    })
}

function handleNodeClick(data) {
  query.cusNode = data.id
  query.pageNum = 1
  load()
}

function load() {
  loading.value = true
  listAutoTestFunctions(query)
    .then(res => {
      rows.value = res.rows || []
      total.value = res.total || 0
      selectedIds.value = []
      selectedRows.value = []
      nextTick(() => tableRef.value?.clearSelection())
    })
    .finally(() => {
      loading.value = false
    })
}

function handleQuery() {
  query.pageNum = 1
  load()
}

function resetQuery() {
  query.cusName = undefined
  query.cusType = undefined
  query.cusNode = undefined
  query.pageNum = 1
  treeRef.value?.setCurrentKey(null)
  load()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  selectedIds.value = selection.map(item => item.id)
}

function defaultForm() {
  return {
    id: undefined,
    cusName: '',
    cusNameZh: '',
    cusNode: query.cusNode || '',
    cusType: 1,
    cusDesc: '',
    cusIsStep: '0',
    cusLanguageType: 1,
    cusCodeBlock: '',
    cusStage: 'debug',
    funcType: 'common',
    systemName: '',
    cusProjectId: undefined,
    params: [],
    tags: []
  }
}

function openAdd() {
  Object.keys(form).forEach(key => delete form[key])
  Object.assign(form, defaultForm())
  paramTab.value = 'in'
  formVisible.value = true
}

function openEdit(row) {
  getAutoTestFunction(row.id).then(res => {
    const detail = res.data || {}
    Object.keys(form).forEach(key => delete form[key])
    Object.assign(form, defaultForm(), detail, {
      cusIsStep: detail.cusIsStep == null ? '0' : String(detail.cusIsStep),
      params: (detail.params || []).map(item => ({ ...item })),
      tags: detail.tags || []
    })
    paramTab.value = 'in'
    formVisible.value = true
  })
}

function addParam(ioType) {
  if (!form.params) form.params = []
  const maxSort = (form.params || []).reduce((max, item) => Math.max(max, Number(item.cusParaSort) || 0), 0)
  form.params.push({
    cusInParaSid: undefined,
    cusParaName: '',
    cusParaNameZh: '',
    cusParaType: 'string',
    cusParaSort: maxSort + 1,
    cusParaIoType: ioType,
    cusParaDesc: '',
    cusParaRequired: 0,
    cusControlType: 'input',
    cusParaDefaultValue: ''
  })
  paramTab.value = ioType
}

function removeParam(row) {
  const index = (form.params || []).indexOf(row)
  if (index >= 0) form.params.splice(index, 1)
}

function saveFunction() {
  formRef.value.validate(valid => {
    if (!valid) return
    saving.value = true
    const request = form.id ? updateAutoTestFunction : addAutoTestFunction
    request({ ...form })
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        formVisible.value = false
        loadTree()
        load()
      })
      .finally(() => {
        saving.value = false
      })
  })
}

function handleCopy(row) {
  proxy.$modal.confirm(`确认复制函数“${row.cusName}”吗？`).then(() => copyAutoTestFunction(row.id)).then(() => {
    proxy.$modal.msgSuccess('复制成功')
    loadTree()
    load()
  })
}

function handleDelete(row) {
  proxy.$modal.confirm(`确认删除函数“${row.cusName}”吗？`).then(() => delAutoTestFunction(row.id)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    loadTree()
    load()
  })
}

function handleBatchDelete() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认删除选中的 ${selectedIds.value.length} 个函数吗？`).then(() => delAutoTestFunction(selectedIds.value.join(','))).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    loadTree()
    load()
  })
}

function openTagDialog() {
  const first = selectedRows.value[0] || {}
  tagNames.value = [...(first.tags || [])]
  tagVisible.value = true
}

function saveTags() {
  setAutoTestFunctionTags({ ids: selectedIds.value, tags: tagNames.value }).then(() => {
    proxy.$modal.msgSuccess('标签已更新')
    tagVisible.value = false
    load()
  })
}

function openAiDialog() {
  Object.assign(aiForm, { cusName: '', cusNameZh: '', cusDesc: '', prompt: '', languageType: 1 })
  aiResult.value = ''
  aiVisible.value = true
}

function handleAiGenerate() {
  aiLoading.value = true
  aiGenerateAutoTestFunction({ ...aiForm })
    .then(res => {
      aiResult.value = res.data?.codeBlock || ''
      proxy.$modal.msg(res.data?.message || 'AI生成完成')
    })
    .finally(() => {
      aiLoading.value = false
    })
}

function applyAiResult() {
  const aiValues = { ...aiForm, codeBlock: aiResult.value }
  aiVisible.value = false
  Object.keys(form).forEach(key => delete form[key])
  Object.assign(form, defaultForm(), {
    cusName: aiValues.cusName,
    cusNameZh: aiValues.cusNameZh,
    cusDesc: aiValues.cusDesc,
    cusLanguageType: aiValues.languageType,
    cusCodeBlock: aiValues.codeBlock
  })
  paramTab.value = 'in'
  formVisible.value = true
}

function handleGenerateSmoke() {
  generateAutoTestSmoke().then(res => {
    proxy.$modal.msg(res.data?.message || '生成冒烟测试任务已创建')
  })
}

loadTree()
load()
</script>

<style scoped>
.function-page { padding: 16px; }
.function-layout { display: flex; gap: 16px; min-height: calc(100vh - 110px); }
.tree-panel { width: 280px; flex-shrink: 0; border: 1px solid var(--el-border-color-lighter); border-radius: 4px; padding: 12px; display: flex; flex-direction: column; background: var(--el-bg-color); }
.panel-title { font-size: 15px; font-weight: 600; margin-bottom: 10px; }
.tree-search { margin-bottom: 10px; }
.function-tree { flex: 1; overflow: auto; min-height: 240px; }
.tree-node { flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 8px; overflow: hidden; }
.tree-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.smoke-btn { margin-top: 12px; width: 100%; }
.content-panel { flex: 1; min-width: 0; }
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.selected-tip { color: var(--el-text-color-secondary); font-size: 13px; }
.function-table { width: 100%; }
.tag-item { margin: 2px 4px 2px 0; }
.function-form { padding-right: 12px; }
.code-input :deep(textarea) { font-family: Consolas, Monaco, monospace; font-size: 13px; }
.param-section { margin-top: 8px; }
.param-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
.param-title { font-weight: 600; }
.ai-alert { margin-bottom: 14px; }
</style>
