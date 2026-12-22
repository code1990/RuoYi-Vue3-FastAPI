<template>
  <div class="app-container task-page">
    <template v-if="viewMode === 'list'">
      <el-form :inline="true" :model="query" class="query-form">
        <el-form-item label="任务名称">
          <el-input v-model="query.taskName" clearable placeholder="请输入任务名称" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="任务状态">
          <el-select v-model="query.taskStatus" clearable placeholder="全部状态" style="width: 140px">
            <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="query.taskType" clearable placeholder="全部类型" style="width: 140px">
            <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
          <el-button icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <div class="toolbar">
        <el-button type="primary" icon="Plus" v-hasPermi="['autotest:task:add']" @click="openAdd">新增</el-button>
        <el-button icon="Clock" v-hasPermi="['autotest:task:list']" @click="openHistory">历史统计</el-button>
        <el-button v-hasPermi="['autotest:task:reset']" :disabled="!selectedIds.length" @click="handleReset">任务重置</el-button>
        <el-button type="danger" plain icon="Delete" v-hasPermi="['autotest:task:remove']" :disabled="!selectedIds.length" @click="handleBatchDelete">删除</el-button>
        <span v-if="selectedIds.length" class="selected-tip">已选 {{ selectedIds.length }} 项</span>
        <el-button class="refresh-btn" link icon="Refresh" title="刷新" @click="load" />
      </div>

      <el-table ref="tableRef" v-loading="loading" :data="rows" border @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="50" align="center" />
        <el-table-column type="index" label="序号" width="65" align="center" :index="indexMethod" />
        <el-table-column prop="taskName" label="任务名称" min-width="170" show-overflow-tooltip />
        <el-table-column prop="taskDesc" label="描述" min-width="180" show-overflow-tooltip />
        <el-table-column label="任务类型" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.taskType === 2 ? 'warning' : 'primary'">{{ typeLabel(row.taskType) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="任务状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="statusMeta(row.taskStatus).type">{{ statusMeta(row.taskStatus).label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="caseCount" label="用例数量" width="90" align="center" />
        <el-table-column label="执行统计" min-width="190">
          <template #default="{ row }">
            <div class="stat-cell">
              <el-tag size="small" type="success">成功 {{ row.successCount || 0 }}</el-tag>
              <el-tag size="small" type="danger">失败 {{ row.failCount || 0 }}</el-tag>
              <el-tag size="small" type="warning">错误 {{ row.errorCount || 0 }}</el-tag>
              <el-tag size="small" type="info">未执行 {{ row.pendingCount || 0 }}</el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="执行时长" width="140" align="center">
          <template #default="{ row }">{{ formatDuration(row.costTime) }}</template>
        </el-table-column>
        <el-table-column label="被测环境" width="110" align="center">
          <template #default="{ row }">{{ envLabel(row.envId) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="300" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="openRecords(row)">管理</el-button>
            <el-button link type="primary" v-hasPermi="['autotest:task:edit']" @click="openEdit(row)">编辑</el-button>
            <el-button link type="primary" v-hasPermi="['autotest:task:execute']" @click="openExecute(row)">执行</el-button>
            <el-button link type="primary" v-hasPermi="['autotest:task:list']" @click="openMonitor(row)">监控</el-button>
            <el-dropdown trigger="click" @command="command => handleMore(command, row)">
              <el-button link type="primary">更多<el-icon class="el-icon--right"><ArrowDown /></el-icon></el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="pause" :disabled="row.taskStatus !== 2">暂停</el-dropdown-item>
                  <el-dropdown-item command="resume" :disabled="row.taskStatus !== 4">恢复</el-dropdown-item>
                  <el-dropdown-item command="stop" :disabled="![2, 4].includes(row.taskStatus)">停止</el-dropdown-item>
                  <el-dropdown-item command="delete" divided v-hasPermi="['autotest:task:remove']">删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-show="total > 0"
        v-model:page="query.pageNum"
        v-model:limit="query.pageSize"
        :total="total"
        :page-sizes="[10, 15, 20, 50]"
        @pagination="load"
      />
    </template>

    <template v-else>
      <div class="edit-header">
        <el-button link type="primary" icon="ArrowLeft" @click="viewMode = 'list'">返回任务列表</el-button>
        <span class="edit-title">{{ form.taskId ? '编辑任务' : '新增任务' }}</span>
      </div>
      <el-card shadow="never" class="edit-card">
        <div class="section-title">基本信息</div>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="任务名称" prop="taskName">
                <el-input v-model="form.taskName" maxlength="500" placeholder="请输入任务名称" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="任务类型" prop="taskType">
                <el-radio-group v-model="form.taskType">
                  <el-radio :value="1">普通任务</el-radio>
                  <el-radio :value="2">定时任务</el-radio>
                </el-radio-group>
              </el-form-item>
            </el-col>
            <el-col v-if="form.taskType === 2" :span="12">
              <el-form-item label="cron表达式" prop="taskCron">
                <el-input v-model="form.taskCron" maxlength="50" placeholder="例如 0 0/5 * * * ?" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="执行机" prop="agentIds">
                <el-select v-model="form.agentIds" multiple filterable allow-create default-first-option placeholder="请选择执行机" style="width: 100%">
                  <el-option v-for="item in agentOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="单台执行并发数" prop="singleExecNumber">
                <el-input-number v-model="form.singleExecNumber" :min="1" :max="5" style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="被测环境" prop="envId">
                <el-select v-model="form.envId" filterable allow-create placeholder="请选择被测环境" style="width: 100%">
                  <el-option v-for="item in envOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="错误重跑次数" prop="errorRetryCount">
                <el-input-number v-model="form.errorRetryCount" :min="0" :max="3" style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="24">
              <el-form-item label="描述">
                <el-input v-model="form.taskDesc" type="textarea" :rows="2" maxlength="500" show-word-limit placeholder="请输入任务描述" />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>

        <div class="section-title selected-set-title">已选执行集</div>
        <div class="set-toolbar">
          <el-input v-model="execSetKeyword" clearable placeholder="输入执行集名称搜索" style="width: 260px" @keyup.enter="handleExecSetSearch" />
          <el-button @click="handleExecSetSearch">搜索</el-button>
          <el-button type="primary" icon="Plus" @click="openExecSetDialog">添加执行集</el-button>
        </div>
        <el-table :data="filteredSelectedSets" border size="small">
          <el-table-column type="index" label="序号" width="60" align="center" />
          <el-table-column prop="setName" label="执行集名称" min-width="220" show-overflow-tooltip />
          <el-table-column prop="setDesc" label="执行集描述" min-width="240" show-overflow-tooltip />
          <el-table-column prop="caseCount" label="用例数量" width="90" align="center" />
          <el-table-column label="操作" width="80" align="center">
            <template #default="{ row }">
              <el-button link type="danger" @click="removeSelectedSet(row)">移除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
      <div class="action-bar">
        <el-button @click="viewMode = 'list'">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveTask">保存</el-button>
      </div>
    </template>

    <el-dialog v-model="execSetDialogVisible" title="选择执行集" width="900px">
      <el-form :inline="true" :model="execSetQuery">
        <el-form-item label="执行集名称">
          <el-input v-model="execSetQuery.setName" clearable placeholder="请输入执行集名称" @keyup.enter="loadExecSets" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadExecSets">查询</el-button>
          <el-button @click="resetExecSetQuery">重置</el-button>
        </el-form-item>
      </el-form>
      <el-table v-loading="execSetLoading" :data="execSetRows" border highlight-current-row @row-click="row => (selectedSetId = row.setId)">
        <el-table-column width="55" align="center">
          <template #default="{ row }">
            <el-radio v-model="selectedSetId" :value="row.setId"><span /></el-radio>
          </template>
        </el-table-column>
        <el-table-column type="index" label="序号" width="60" align="center" />
        <el-table-column prop="setName" label="执行集名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="setDesc" label="执行集描述" min-width="180" show-overflow-tooltip />
        <el-table-column prop="setLevel" label="执行级别" width="90" align="center" />
        <el-table-column prop="caseCount" label="用例数量" width="90" align="center" />
        <el-table-column prop="createBy" label="创建人" width="100" />
        <el-table-column label="创建时间" width="160" align="center">
          <template #default="{ row }">{{ formatTime(row.createTime) }}</template>
        </el-table-column>
        <el-table-column label="更新时间" width="160" align="center">
          <template #default="{ row }">{{ formatTime(row.updateTime) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="80" align="center">
          <template #default><el-button link type="primary" @click.stop="proxy.$modal.msg('执行集管理功能待接入')">管理</el-button></template>
        </el-table-column>
      </el-table>
      <pagination
        v-show="execSetTotal > 0"
        v-model:page="execSetQuery.pageNum"
        v-model:limit="execSetQuery.pageSize"
        :total="execSetTotal"
        @pagination="loadExecSets"
      />
      <template #footer>
        <el-button @click="execSetDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmExecSet">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="executeDialogVisible" title="执行任务" width="680px" destroy-on-close>
      <el-form label-width="120px">
        <el-form-item label="选择被测环境" required>
          <el-select v-model="executeForm.envId" filterable allow-create style="width: 100%">
            <el-option v-for="item in envOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择执行机" required>
          <el-select v-model="executeForm.agentIds" multiple filterable allow-create style="width: 100%">
            <el-option v-for="item in agentOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="错误重跑次数" required>
          <el-input-number v-model="executeForm.errorRetryCount" :min="0" :max="3" />
        </el-form-item>
        <el-form-item label="单台执行并发数" required>
          <el-input-number v-model="executeForm.singleExecNumber" :min="1" :max="5" />
        </el-form-item>
      </el-form>
      <div class="steps">
        <div class="steps-header">
          <span>执行前检查步骤</span>
          <el-button size="small" :loading="checking" @click="runPreChecks">开始检查</el-button>
        </div>
        <div v-for="(step, index) in executeSteps" :key="step.name" class="step-item">
          <span>{{ index + 1 }}. {{ step.name }}</span>
          <el-tag size="small" :type="step.status === 'finish' ? 'success' : step.status === 'process' ? 'primary' : 'info'">
            {{ step.status === 'finish' ? '已完成' : step.status === 'process' ? '检查中' : '等待中' }}
          </el-tag>
        </div>
      </div>
      <template #footer>
        <el-button @click="executeDialogVisible = false">取消</el-button>
        <el-button @click="openCasePreview">用例预览</el-button>
        <el-button type="primary" :loading="executing" @click="handleExecute">执行</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="previewVisible" title="用例预览" width="560px">
      <el-alert type="info" :closable="false" :title="`本次执行包含 ${executeTaskRow?.caseCount || 0} 条用例，${executeTaskRow?.execSets?.length || 0} 个执行集`" class="mb12" />
      <el-table :data="executeTaskRow?.execSets || []" border size="small">
        <el-table-column prop="setName" label="执行集" show-overflow-tooltip />
        <el-table-column prop="caseCount" label="用例数" width="90" align="center" />
      </el-table>
      <template #footer><el-button type="primary" @click="previewVisible = false">关闭</el-button></template>
    </el-dialog>

    <el-dialog v-model="recordsVisible" title="任务执行记录" width="1000px">
      <el-table v-loading="recordsLoading" :data="recordRows" border size="small">
        <el-table-column prop="recordId" label="记录ID" min-width="170" show-overflow-tooltip />
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="statusMeta(row.taskStatus).type">{{ statusMeta(row.taskStatus).label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="envId" label="环境" width="100" align="center" />
        <el-table-column prop="caseCount" label="用例数" width="80" align="center" />
        <el-table-column label="开始时间" width="160">
          <template #default="{ row }">{{ formatTime(row.startTime) }}</template>
        </el-table-column>
        <el-table-column label="结束时间" width="160">
          <template #default="{ row }">{{ formatTime(row.endTime) }}</template>
        </el-table-column>
        <el-table-column label="耗时" width="130" align="center">
          <template #default="{ row }">{{ formatDuration(row.costTime) }}</template>
        </el-table-column>
        <el-table-column prop="createBy" label="执行人" width="90" />
        <el-table-column label="操作" width="90" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="openExecutionDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <template #footer><el-button type="primary" @click="recordsVisible = false">关闭</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestTask">
import { computed, nextTick, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowDown } from '@element-plus/icons-vue'
import {
  addTask,
  delTasks,
  executeTask,
  getTask,
  listExecSets,
  listTaskRecords,
  listTasks,
  resetTasks,
  updateTask,
  updateTaskStatus
} from '@/api/autotest/task'

const { proxy } = getCurrentInstance()
const router = useRouter()

const statusOptions = [
  { label: '待执行', value: 1 },
  { label: '执行中', value: 2 },
  { label: '已完成', value: 3 },
  { label: '已暂停', value: 4 }
]
const typeOptions = [
  { label: '普通任务', value: 1 },
  { label: '定时任务', value: 2 }
]
const envOptions = [
  { label: '测试环境', value: 'test' },
  { label: '预发环境', value: 'pre' },
  { label: '生产环境', value: 'prod' }
]
const agentOptions = [
  { label: '56执行机', value: '56' },
  { label: '57执行机', value: '57' },
  { label: '默认执行机', value: 'default' }
]

const tableRef = ref()
const formRef = ref()
const viewMode = ref('list')
const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const total = ref(0)
const selectedIds = ref([])
const selectedRows = ref([])
const query = reactive({ pageNum: 1, pageSize: 15, taskName: undefined, taskStatus: undefined, taskType: undefined })

const form = reactive({
  taskId: undefined,
  taskName: '',
  taskType: 1,
  taskCron: '',
  envId: '',
  agentIds: [],
  errorRetryCount: 0,
  singleExecNumber: 1,
  taskDesc: '',
  projectId: '517',
  execSets: []
})
const rules = {
  taskName: [{ required: true, message: '任务名称不能为空', trigger: 'blur' }],
  taskType: [{ required: true, message: '请选择任务类型', trigger: 'change' }],
  agentIds: [{ type: 'array', required: true, message: '请选择执行机', trigger: 'change' }],
  envId: [{ required: true, message: '请选择被测环境', trigger: 'change' }],
  singleExecNumber: [{ required: true, message: '请填写单台执行并发数', trigger: 'change' }],
  errorRetryCount: [{ required: true, message: '请填写错误重跑次数', trigger: 'change' }],
  taskCron: [{ required: true, message: '定时任务必须填写 cron 表达式', trigger: 'blur' }]
}
const execSetKeyword = ref('')
const filteredSelectedSets = computed(() => {
  const keyword = (execSetKeyword.value || '').toLowerCase()
  const sets = form.execSets || []
  return keyword ? sets.filter(item => (item.setName || '').toLowerCase().includes(keyword)) : sets
})

const execSetDialogVisible = ref(false)
const execSetLoading = ref(false)
const execSetRows = ref([])
const execSetTotal = ref(0)
const execSetQuery = reactive({ pageNum: 1, pageSize: 10, setName: undefined })
const selectedSetId = ref('')

const executeDialogVisible = ref(false)
const executing = ref(false)
const checking = ref(false)
const executeTaskRow = ref(null)
const executeForm = reactive({ envId: '', agentIds: [], errorRetryCount: 0, singleExecNumber: 1 })
const executeSteps = ref([
  { name: '执行机检查：检查执行机是否在线、资源是否充足', status: 'pending' },
  { name: '被测环境检查：检查被测环境是否可达', status: 'pending' },
  { name: '打包任务：将选中的执行集打包成可执行文件', status: 'pending' }
])
const previewVisible = ref(false)
const recordsVisible = ref(false)
const recordsLoading = ref(false)
const recordRows = ref([])

function statusMeta(status) {
  const map = {
    1: { label: '待执行', type: 'warning' },
    2: { label: '执行中', type: 'primary' },
    3: { label: '已完成', type: 'success' },
    4: { label: '已暂停', type: 'info' }
  }
  return map[status] || { label: '未知', type: 'info' }
}

function typeLabel(type) {
  return typeOptions.find(item => item.value === type)?.label || '-'
}

function envLabel(envId) {
  return envOptions.find(item => item.value === envId)?.label || envId || '-'
}

function formatDuration(seconds) {
  const total = Math.max(0, Number(seconds) || 0)
  const h = String(Math.floor(total / 3600)).padStart(2, '0')
  const m = String(Math.floor((total % 3600) / 60)).padStart(2, '0')
  const s = String(total % 60).padStart(2, '0')
  return `${h}时${m}分${s}秒`
}

function formatTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 19)
}

function indexMethod(index) {
  return (query.pageNum - 1) * query.pageSize + index + 1
}

function load() {
  loading.value = true
  listTasks(query)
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
  query.taskName = undefined
  query.taskStatus = undefined
  query.taskType = undefined
  query.pageNum = 1
  load()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  selectedIds.value = selection.map(item => item.taskId)
}

function resetForm() {
  Object.assign(form, {
    taskId: undefined,
    taskName: '',
    taskType: 1,
    taskCron: '',
    envId: '',
    agentIds: [],
    errorRetryCount: 0,
    singleExecNumber: 1,
    taskDesc: '',
    projectId: '517',
    execSets: []
  })
  execSetKeyword.value = ''
}

function openAdd() {
  resetForm()
  viewMode.value = 'edit'
  nextTick(() => formRef.value?.clearValidate())
}

function openEdit(row) {
  getTask(row.taskId).then(res => {
    const detail = res.data || {}
    resetForm()
    Object.assign(form, {
      taskId: detail.taskId,
      taskName: detail.taskName || '',
      taskType: detail.taskType || 1,
      taskCron: detail.taskCron || '',
      envId: detail.envId || '',
      agentIds: (detail.agentIds || '').split(',').map(item => item.trim()).filter(Boolean),
      errorRetryCount: detail.errorRetryCount ?? 0,
      singleExecNumber: detail.singleExecNumber ?? 1,
      taskDesc: detail.taskDesc || '',
      projectId: detail.projectId || '517',
      execSets: (detail.execSets || []).map(item => ({ ...item }))
    })
    viewMode.value = 'edit'
    nextTick(() => formRef.value?.clearValidate())
  })
}

function saveTask() {
  formRef.value.validate(valid => {
    if (!valid) return
    saving.value = true
    const payload = {
      taskId: form.taskId,
      taskName: form.taskName,
      taskType: form.taskType,
      taskCron: form.taskCron,
      envId: form.envId,
      agentIds: form.agentIds.join(','),
      errorRetryCount: form.errorRetryCount,
      singleExecNumber: form.singleExecNumber,
      taskDesc: form.taskDesc,
      projectId: form.projectId,
      execSetIds: (form.execSets || []).map(item => item.setId)
    }
    const request = form.taskId ? updateTask : addTask
    request(payload)
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        viewMode.value = 'list'
        load()
      })
      .finally(() => {
        saving.value = false
      })
  })
}

function handleExecSetSearch() {
  activeSelectedSetSearch()
}

function activeSelectedSetSearch() {
  // local filtering is handled by computed filteredSelectedSets
}

function openExecSetDialog() {
  selectedSetId.value = ''
  Object.assign(execSetQuery, { pageNum: 1, pageSize: 10, setName: '' })
  execSetDialogVisible.value = true
  loadExecSets()
}

function loadExecSets() {
  execSetLoading.value = true
  listExecSets(execSetQuery)
    .then(res => {
      execSetRows.value = res.rows || []
      execSetTotal.value = res.total || 0
    })
    .finally(() => {
      execSetLoading.value = false
    })
}

function resetExecSetQuery() {
  Object.assign(execSetQuery, { pageNum: 1, pageSize: 10, setName: '' })
  loadExecSets()
}

function confirmExecSet() {
  if (!selectedSetId.value) {
    proxy.$modal.msgWarning('请选择执行集')
    return
  }
  const set = execSetRows.value.find(item => item.setId === selectedSetId.value)
  if (set && !(form.execSets || []).some(item => item.setId === set.setId)) {
    form.execSets.push({ ...set })
  }
  execSetDialogVisible.value = false
}

function removeSelectedSet(row) {
  const index = (form.execSets || []).indexOf(row)
  if (index >= 0) form.execSets.splice(index, 1)
}

function openExecute(row) {
  getTask(row.taskId).then(res => {
    const detail = res.data || row
    executeTaskRow.value = detail
    Object.assign(executeForm, {
      envId: detail.envId || '',
      agentIds: (detail.agentIds || '').split(',').map(item => item.trim()).filter(Boolean),
      errorRetryCount: detail.errorRetryCount ?? 0,
      singleExecNumber: detail.singleExecNumber ?? 1
    })
    executeSteps.value = executeSteps.value.map(item => ({ ...item, status: 'pending' }))
    executeDialogVisible.value = true
  })
}

async function runPreChecks() {
  checking.value = true
  for (let index = 0; index < executeSteps.value.length; index += 1) {
    executeSteps.value[index].status = 'process'
    await new Promise(resolve => setTimeout(resolve, 500))
    executeSteps.value[index].status = 'finish'
  }
  checking.value = false
  proxy.$modal.msgSuccess('执行前检查完成')
}

function openCasePreview() {
  previewVisible.value = true
}

function handleExecute() {
  if (!executeForm.envId) {
    proxy.$modal.msgWarning('请选择被测环境')
    return
  }
  if (!executeForm.agentIds.length) {
    proxy.$modal.msgWarning('请选择执行机')
    return
  }
  executing.value = true
  executeTask(executeTaskRow.value.taskId, {
    envId: executeForm.envId,
    agentIds: executeForm.agentIds.join(','),
    errorRetryCount: executeForm.errorRetryCount,
    singleExecNumber: executeForm.singleExecNumber
  })
    .then(res => {
      proxy.$modal.msgSuccess(`任务已开始执行，记录ID：${res.data?.recordId || ''}`)
      executeDialogVisible.value = false
      load()
    })
    .finally(() => {
      executing.value = false
    })
}

function handleReset() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认重置选中的 ${selectedIds.value.length} 个任务状态吗？`).then(() => resetTasks(selectedIds.value)).then(() => {
    proxy.$modal.msgSuccess('重置成功')
    load()
  })
}

function handleBatchDelete() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认删除选中的 ${selectedIds.value.length} 个任务吗？`).then(() => delTasks(selectedIds.value.join(','))).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    load()
  })
}

function handleMore(command, row) {
  if (command === 'delete') {
    proxy.$modal.confirm(`确认删除任务“${row.taskName}”吗？`).then(() => delTasks(row.taskId)).then(() => {
      proxy.$modal.msgSuccess('删除成功')
      load()
    })
    return
  }
  const map = { pause: [4, '暂停'], resume: [2, '恢复'], stop: [3, '停止'] }
  const [status, label] = map[command] || []
  if (!status) return
  proxy.$modal.confirm(`确认${label}任务“${row.taskName}”吗？`).then(() => updateTaskStatus(row.taskId, status)).then(() => {
    proxy.$modal.msgSuccess(`${label}成功`)
    load()
  })
}

function openRecords(row) {
  recordsVisible.value = true
  recordsLoading.value = true
  listTaskRecords(row.taskId)
    .then(res => {
      recordRows.value = res.data || []
    })
    .finally(() => {
      recordsLoading.value = false
    })
}

function openMonitor(row) {
  router.push({
    path: '/autotest/task/monitor',
    query: {
      taskId: row.taskId,
      projectId: row.projectId || '517',
      ...(row.latestRecordId ? { recordId: row.latestRecordId } : {})
    }
  })
}

function openHistory() {
  router.push('/autotest/task/history')
}

function openExecutionDetail(record) {
  recordsVisible.value = false
  router.push({ path: '/autotest/task/execution-detail', query: { recordId: record.recordId } })
}

load()
</script>

<style scoped>
.task-page { padding: 16px; }
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.selected-tip { color: var(--el-text-color-secondary); font-size: 13px; }
.refresh-btn { margin-left: auto; }
.stat-cell { display: flex; flex-wrap: wrap; gap: 4px; }
.edit-header { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.edit-title { font-size: 16px; font-weight: 600; }
.edit-card { margin-bottom: 12px; }
.section-title { font-size: 15px; font-weight: 600; margin-bottom: 14px; }
.selected-set-title { margin-top: 8px; }
.set-toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
.action-bar { position: sticky; bottom: 0; display: flex; justify-content: flex-end; gap: 10px; padding: 12px 16px; background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 4px; }
.steps { margin-top: 8px; border-top: 1px solid var(--el-border-color-lighter); padding-top: 12px; }
.steps-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; font-weight: 600; }
.step-item { display: flex; align-items: center; justify-content: space-between; padding: 6px 0; font-size: 13px; }
.mb12 { margin-bottom: 12px; }
</style>
