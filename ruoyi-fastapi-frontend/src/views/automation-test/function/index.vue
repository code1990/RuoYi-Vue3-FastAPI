<template>
  <div class="app-container function-page">
    <el-tabs v-model="activeTab" class="page-tabs" @tab-change="handleTabChange">
      <el-tab-pane label="接口函数" name="interface" />
      <el-tab-pane label="UI函数" name="ui" />
      <el-tab-pane label="编辑函数" name="edit" />
    </el-tabs>

    <div v-if="activeTab === 'interface'" class="function-layout">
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

    <el-card v-else-if="activeTab === 'ui'" shadow="never" class="ui-placeholder">
      <el-empty description="UI函数模块建设中" />
    </el-card>

    <div v-else class="edit-view">
      <el-card shadow="never" class="edit-card">
        <div class="section-title">基本信息</div>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
          <el-row :gutter="16">
            <el-col :span="8">
              <el-form-item label="函数名称" prop="cusName">
                <el-input v-model="form.cusName" maxlength="200" placeholder="请输入函数名称" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="函数中文名称" prop="cusNameZh">
                <el-input v-model="form.cusNameZh" maxlength="500" placeholder="请输入函数中文名称" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="系统名称" prop="systemName">
                <el-select v-model="form.systemName" filterable allow-create default-first-option placeholder="请选择系统名称" style="width: 100%">
                  <el-option v-for="item in systemNameOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="函数层级" prop="cusNode">
                <el-input :model-value="selectedNodePath" readonly placeholder="点击选择函数层级" class="clickable-input" @click="openNodeDialog" />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="是否步骤函数" prop="isStepFunction">
                <el-radio-group v-model="form.isStepFunction">
                  <el-radio :value="1">是</el-radio>
                  <el-radio :value="0">否</el-radio>
                </el-radio-group>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="功能类型" prop="funcType">
                <el-select v-model="form.funcType" style="width: 100%" @change="handleFuncTypeChange">
                  <el-option v-for="item in funcTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="语言" prop="cusLanguageType">
                <el-select v-model="form.cusLanguageType" style="width: 100%">
                  <el-option v-for="item in languageOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="函数类型">
                <el-input :model-value="cusTypeLabel" readonly />
              </el-form-item>
            </el-col>
            <el-col :span="16">
              <el-form-item label="函数描述">
                <el-input v-model="form.cusDesc" type="textarea" :rows="2" placeholder="请输入函数描述" />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>

        <el-tabs v-model="configTab" class="config-tabs">
          <el-tab-pane label="入参配置" name="in" />
          <el-tab-pane label="出参配置" name="out" />
          <el-tab-pane label="函数体" name="code" />
        </el-tabs>

        <div v-if="configTab === 'in' || configTab === 'out'">
          <div class="param-toolbar">
            <span class="param-title">{{ configTab === 'in' ? '入参配置' : '出参配置' }}</span>
            <el-button type="primary" size="small" icon="Plus" @click="addParam(configTab)">新增</el-button>
          </div>
          <el-table :data="currentParams" border size="small" class="param-table">
            <el-table-column label="#" width="42" align="center">
              <template #default="{ $index }">{{ $index + 1 }}</template>
            </el-table-column>
            <el-table-column label="名称" min-width="130">
              <template #default="{ row }"><el-input v-model="row.cusParaName" size="small" placeholder="参数名" /></template>
            </el-table-column>
            <el-table-column label="中文名" min-width="130">
              <template #default="{ row }"><el-input v-model="row.cusParaNameZh" size="small" placeholder="中文名" /></template>
            </el-table-column>
            <el-table-column label="数据类型" width="120">
              <template #default="{ row }">
                <el-select v-model="row.cusParaType" size="small">
                  <el-option v-for="item in paramTypeOptions" :key="item" :label="item" :value="item" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="数据精度" width="100">
              <template #default="{ row }"><el-input v-model="row.cusParaLength" size="small" placeholder="精度" /></template>
            </el-table-column>
            <el-table-column label="控件类型" width="120">
              <template #default="{ row }">
                <el-select v-model="row.cusControlType" size="small">
                  <el-option v-for="item in controlTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column label="枚举" min-width="120">
              <template #default="{ row }"><el-input v-model="row.cusParaEnum" size="small" placeholder="字典项" /></template>
            </el-table-column>
            <el-table-column label="默认值" min-width="120">
              <template #default="{ row }"><el-input v-model="row.cusParaDefaultValue" size="small" placeholder="默认值" /></template>
            </el-table-column>
            <el-table-column label="必填" width="70" align="center">
              <template #default="{ row }">
                <el-checkbox :model-value="Number(row.cusParaRequired) === 1" @update:model-value="value => (row.cusParaRequired = value ? 1 : 0)" />
              </template>
            </el-table-column>
            <el-table-column label="操作" width="130" align="center">
              <template #default="{ row }">
                <el-button link type="primary" size="small" icon="Top" title="上移" @click="moveParam(row, -1)" />
                <el-button link type="primary" size="small" icon="Bottom" title="下移" @click="moveParam(row, 1)" />
                <el-button link type="danger" size="small" icon="Delete" title="删除" @click="removeParam(row)" />
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div v-else class="code-panel">
          <el-input v-model="form.cusCodeBlock" type="textarea" :rows="18" class="code-input" spellcheck="false" placeholder="请输入函数代码" />
        </div>
      </el-card>

      <div class="action-bar">
        <el-button @click="cancelEdit">取消</el-button>
        <el-button type="primary" plain :loading="debugLoading" @click="handleDebug">调试</el-button>
        <el-button type="primary" :loading="saving" @click="saveFunction">保存</el-button>
      </div>
    </div>

    <el-dialog v-model="nodeDialogVisible" title="选择函数层级" width="420px">
      <el-tree
        :data="treeData"
        node-key="id"
        default-expand-all
        highlight-current
        :current-node-key="form.cusNode"
        :expand-on-click-node="false"
        @node-click="handleSelectNode"
      >
        <template #default="{ data }">
          <span class="tree-node"><span class="tree-name">{{ data.name }}</span></span>
        </template>
      </el-tree>
      <template #footer>
        <el-button @click="nodeDialogVisible = false">取消</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="debugVisible" title="调试结果" width="680px">
      <el-alert type="info" :closable="false" title="调试为占位接口，当前不会实际执行函数代码。" class="ai-alert" />
      <pre class="debug-result">{{ debugResult }}</pre>
      <template #footer>
        <el-button type="primary" @click="debugVisible = false">关闭</el-button>
      </template>
    </el-dialog>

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
        <el-form-item label="语言">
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
        <el-button type="primary" :disabled="!aiResult" @click="applyAiResult">填入编辑表单</el-button>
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
  debugAutoTestFunction,
  delAutoTestFunction,
  generateAutoTestSmoke,
  getAutoTestFunction,
  listAutoTestFunctionTree,
  listAutoTestFunctions,
  setAutoTestFunctionTags,
  updateAutoTestFunction
} from '@/api/autotest/function'

const { proxy } = getCurrentInstance()
const { autotest_system_name } = proxy.useDict('autotest_system_name')

const cusTypeOptions = [
  { label: '普通函数', value: 1 },
  { label: '业务函数', value: 2 },
  { label: '步骤函数', value: 3 },
  { label: '工具函数', value: 4 }
]
const funcTypeOptions = [
  { label: '普通函数', value: 'normal', cusType: 1 },
  { label: '业务函数', value: 'business', cusType: 2 },
  { label: '步骤函数', value: 'step', cusType: 3 },
  { label: '工具函数', value: 'tool', cusType: 4 }
]
const languageOptions = [
  { label: 'python', value: 1 },
  { label: 'java', value: 2 },
  { label: 'javascript', value: 3 },
  { label: 'shell', value: 4 },
  { label: 'sql', value: 5 },
  { label: '麦语言', value: 6 }
]
const paramTypeOptions = ['String', 'Int', 'Long', 'Decimal', 'Boolean', 'Date', 'DateTime', 'List', 'JSON', 'Object']
const controlTypeOptions = [
  { label: '输入框', value: 'input' },
  { label: '文本域', value: 'textarea' },
  { label: '下拉框', value: 'select' },
  { label: '数字框', value: 'number' },
  { label: '开关', value: 'switch' },
  { label: '日期', value: 'date' },
  { label: '代码', value: 'code' }
]
const fallbackSystemOptions = [
  { label: '核心业务系统', value: 'core' },
  { label: '交易系统', value: 'trade' },
  { label: '公共平台', value: 'platform' },
  { label: '行情系统', value: 'market' }
]

const treeRef = ref()
const tableRef = ref()
const formRef = ref()
const treeLoading = ref(false)
const treeKeyword = ref('')
const treeData = ref([])
const loading = ref(false)
const saving = ref(false)
const debugLoading = ref(false)
const rows = ref([])
const total = ref(0)
const selectedIds = ref([])
const selectedRows = ref([])
const activeTab = ref('interface')
const configTab = ref('in')
const nodeDialogVisible = ref(false)
const debugVisible = ref(false)
const debugResult = ref('')
const query = reactive({ pageNum: 1, pageSize: 15, cusName: undefined, cusType: undefined, cusNode: undefined })

const systemNameOptions = computed(() => {
  const dicts = autotest_system_name?.value || []
  return dicts.length ? dicts : fallbackSystemOptions
})

function normalizeFuncType(value) {
  if (!value) return 'normal'
  if (value === 'common') return 'normal'
  return value
}

function cusTypeFromFuncType(funcType) {
  return funcTypeOptions.find(item => item.value === normalizeFuncType(funcType))?.cusType ?? 1
}

function defaultForm() {
  return {
    id: undefined,
    cusName: '',
    cusNameZh: '',
    systemName: '',
    cusNode: query.cusNode || '',
    isStepFunction: 0,
    funcType: 'normal',
    cusType: 1,
    cusLanguageType: 1,
    cusDesc: '',
    cusCodeBlock: '',
    cusStage: 'debug',
    cusProjectId: undefined,
    params: [],
    tags: []
  }
}

const form = reactive(defaultForm())
const rules = {
  cusName: [{ required: true, message: '函数名称不能为空', trigger: 'blur' }],
  cusNameZh: [{ required: true, message: '函数中文名称不能为空', trigger: 'blur' }],
  systemName: [{ required: true, message: '请选择系统名称', trigger: 'change' }],
  cusNode: [{ required: true, message: '请选择函数层级', trigger: 'change' }],
  isStepFunction: [{ required: true, message: '请选择是否步骤函数', trigger: 'change' }],
  funcType: [{ required: true, message: '请选择功能类型', trigger: 'change' }],
  cusLanguageType: [{ required: true, message: '请选择语言', trigger: 'change' }]
}
const currentParams = computed(() =>
  (form.params || []).filter(item => (item.cusParaIoType || 'in').toLowerCase() === configTab.value)
)
const cusTypeLabel = computed(() => {
  const option = cusTypeOptions.find(item => item.value === form.cusType)
  return option?.label || optionLabel(cusTypeOptions, form.cusType)
})
const selectedNodePath = computed(() => findNodePath(treeData.value, form.cusNode))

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

function findNodePath(nodes, nodeId, parents = []) {
  for (const node of nodes || []) {
    const path = [...parents, node.name]
    if (node.id === nodeId) return path.join(' / ')
    const childPath = findNodePath(node.children || [], nodeId, path)
    if (childPath) return childPath
  }
  return ''
}

function filterNode(value, data) {
  if (!value) return true
  return (data.name || '').toLowerCase().includes(value.toLowerCase())
}

watch(treeKeyword, value => treeRef.value?.filter(value))

function handleTabChange(name) {
  if (name === 'edit' && !form.cusNode && treeData.value.length) {
    form.cusNode = treeData.value[0].id
  }
}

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

function resetFormData(payload) {
  Object.keys(form).forEach(key => delete form[key])
  Object.assign(form, defaultForm(), payload)
}

function openAdd() {
  resetFormData({})
  configTab.value = 'in'
  activeTab.value = 'edit'
  nextTick(() => formRef.value?.clearValidate())
}

function openEdit(row) {
  getAutoTestFunction(row.id).then(res => {
    const detail = res.data || {}
    const funcType = normalizeFuncType(detail.funcType)
    const stepValue = detail.isStepFunction == null
      ? String(detail.cusIsStep) === '1' ? 1 : 0
      : Number(detail.isStepFunction) ? 1 : 0
    resetFormData({
      ...detail,
      funcType,
      cusType: detail.cusType ?? cusTypeFromFuncType(funcType),
      isStepFunction: stepValue,
      params: (detail.params || []).map(item => ({ ...item })),
      tags: detail.tags || []
    })
    configTab.value = 'in'
    activeTab.value = 'edit'
    nextTick(() => formRef.value?.clearValidate())
  })
}

function cancelEdit() {
  activeTab.value = 'interface'
}

function openNodeDialog() {
  nodeDialogVisible.value = true
}

function handleSelectNode(data) {
  form.cusNode = data.id
  nodeDialogVisible.value = false
  formRef.value?.clearValidate('cusNode')
}

function handleFuncTypeChange(value) {
  form.cusType = cusTypeFromFuncType(value)
}

function addParam(ioType) {
  if (!form.params) form.params = []
  const group = form.params.filter(item => (item.cusParaIoType || 'in').toLowerCase() === ioType)
  form.params.push({
    cusInParaSid: undefined,
    cusParaName: '',
    cusParaNameZh: '',
    cusParaType: 'String',
    cusParaLength: '',
    cusParaSort: group.length + 1,
    cusParaIoType: ioType,
    cusParaDesc: '',
    cusParaRequired: 0,
    cusControlType: 'input',
    cusParaEnum: '',
    cusParaDefaultValue: ''
  })
}

function removeParam(row) {
  const index = (form.params || []).indexOf(row)
  if (index >= 0) form.params.splice(index, 1)
  renumberParams((row.cusParaIoType || 'in').toLowerCase())
}

function moveParam(row, offset) {
  const ioType = (row.cusParaIoType || 'in').toLowerCase()
  const list = form.params || []
  const group = list.filter(item => (item.cusParaIoType || 'in').toLowerCase() === ioType)
  const currentIndex = group.indexOf(row)
  const targetIndex = currentIndex + offset
  if (targetIndex < 0 || targetIndex >= group.length) return
  const currentFullIndex = list.indexOf(row)
  const targetFullIndex = list.indexOf(group[targetIndex])
  list.splice(currentFullIndex, 1)
  list.splice(targetFullIndex, 0, row)
  renumberParams(ioType)
}

function renumberParams(ioType) {
  let sortNo = 1
  ;(form.params || []).forEach(item => {
    if ((item.cusParaIoType || 'in').toLowerCase() === ioType) {
      item.cusParaSort = sortNo++
    }
  })
}

function saveFunction() {
  formRef.value.validate(valid => {
    if (!valid) return
    saving.value = true
    const request = form.id ? updateAutoTestFunction : addAutoTestFunction
    request({ ...form })
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        activeTab.value = 'interface'
        loadTree()
        load()
      })
      .finally(() => {
        saving.value = false
      })
  })
}

function handleDebug() {
  formRef.value.validate(valid => {
    if (!valid) return
    debugLoading.value = true
    debugAutoTestFunction({ ...form })
      .then(res => {
        debugResult.value = JSON.stringify(res.data || {}, null, 2)
        debugVisible.value = true
      })
      .finally(() => {
        debugLoading.value = false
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
  const values = { ...aiForm, codeBlock: aiResult.value }
  aiVisible.value = false
  resetFormData({
    cusName: values.cusName,
    cusNameZh: values.cusNameZh,
    cusDesc: values.cusDesc,
    cusLanguageType: values.languageType,
    cusCodeBlock: values.codeBlock
  })
  configTab.value = 'in'
  activeTab.value = 'edit'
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
.page-tabs { margin-bottom: 4px; }
.function-layout { display: flex; gap: 16px; min-height: calc(100vh - 150px); }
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
.ui-placeholder { min-height: 360px; }
.edit-view { padding-bottom: 12px; }
.edit-card { margin-bottom: 12px; }
.section-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
.clickable-input :deep(input) { cursor: pointer; }
.config-tabs { margin-top: 8px; }
.param-toolbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.param-title { font-weight: 600; }
.param-table { width: 100%; }
.code-input :deep(textarea) { font-family: Consolas, Monaco, monospace; font-size: 13px; }
.action-bar { position: sticky; bottom: 0; display: flex; justify-content: flex-end; gap: 10px; padding: 12px 16px; background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 4px; }
.debug-result { max-height: 360px; overflow: auto; margin: 0; padding: 12px; background: #f5f7fa; border-radius: 4px; font-size: 12px; line-height: 1.6; }
.ai-alert { margin-bottom: 14px; }
</style>
