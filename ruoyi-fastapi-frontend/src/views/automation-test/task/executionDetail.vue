<template>
  <div class="app-container exec-detail-page">
    <el-card shadow="never" class="summary-card">
      <div class="page-heading">
        <div class="heading-left">
          <span class="heading-bar" />
          <span class="heading-title">执行详情</span>
        </div>
        <el-button @click="goBack">返回</el-button>
      </div>
      <div class="summary-header">
        <div class="title-area">
          <div class="task-title">
            <span class="task-name-text">{{ detail.taskName || '-' }}</span>
            <el-tag :type="statusMeta(detail.taskStatus).type" effect="dark">{{ statusMeta(detail.taskStatus).label }}</el-tag>
            <el-button link type="primary" icon="CopyDocument" title="复制执行ID" @click="copyRecordId" />
          </div>
          <div class="meta-line">执行ID: {{ detail.recordId || recordId || '-' }}</div>
          <div class="meta-line meta-row">
            <span>开始时间: {{ formatTime(detail.startTime) }}</span>
            <span>已耗时: {{ detail.costTimeText || formatDuration(detail.costTime) }}</span>
          </div>
          <div class="meta-line">结束时间: {{ detail.endTime ? formatTime(detail.endTime) : '-' }}</div>
        </div>

        <div class="summary-center">
          <div class="progress-ring">
            <el-progress type="circle" :percentage="detail.progress || 0" :width="72" :stroke-width="6" />
            <div class="progress-label">总进度</div>
          </div>
          <div class="stat-block">
            <div class="stat-row-top">
              <div class="stat-item"><strong>{{ detail.totalCase || 0 }}</strong><span>总用例</span></div>
              <div class="stat-item"><strong>{{ detail.executedCount || 0 }}</strong><span>已执行</span></div>
              <div class="stat-item"><strong>{{ detail.pendingCount || 0 }}</strong><span>未执行</span></div>
            </div>
            <div class="stat-row-bottom">
              <span class="success-text">成功: {{ detail.successCount || 0 }}</span>
              <span class="danger-text">失败: {{ detail.failCount || 0 }}</span>
              <span class="warning-text">错误: {{ detail.errorCount || 0 }}</span>
            </div>
          </div>
        </div>

        <div class="action-buttons">
          <el-button type="primary" :disabled="detail.taskStatus !== 2" @click="handleStatus(4, '暂停')">暂停</el-button>
          <el-button :disabled="detail.taskStatus !== 4" @click="handleStatus(2, '恢复')">恢复</el-button>
          <el-button type="danger" :disabled="![2, 4].includes(detail.taskStatus)" @click="handleStatus(3, '停止')">停止</el-button>
          <el-button :disabled="detail.taskStatus !== 3" @click="handleRerun">重新执行</el-button>
          <el-button type="primary" class="config-button" @click="openConfig">执行配置</el-button>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" class="list-card">
      <el-form :inline="true" :model="query" class="query-form filter-bar">
        <el-form-item>
          <el-input v-model="query.caseName" clearable placeholder="请输入用例名称" style="width: 220px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.setId" clearable placeholder="请选择执行集" style="width: 200px">
            <el-option v-for="item in setOptions" :key="item.setId" :label="item.setName" :value="item.setId" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-select v-model="query.resultStatus" clearable placeholder="请选择用例状态" style="width: 170px">
            <el-option v-for="item in resultStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-input v-model="query.agent" clearable placeholder="请输入执行机" style="width: 170px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleQuery">查询</el-button>
          <el-button @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="rows" border class="case-table">
        <el-table-column type="selection" width="50" align="center" />
        <el-table-column prop="caseName" label="用例名称" min-width="240" show-overflow-tooltip />
        <el-table-column prop="setName" label="所属执行集" min-width="200" show-overflow-tooltip />
        <el-table-column label="执行机" width="140" show-overflow-tooltip>
          <template #default="{ row }">{{ row.agentAddress || row.agentId || '-' }}</template>
        </el-table-column>
        <el-table-column label="用例状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="statusMeta(row.resultStatus).type">{{ statusMeta(row.resultStatus).label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="步骤进度" width="220" align="center">
          <template #default="{ row }">
            <div class="step-progress" @click="openSteps(row)">
              <el-progress :percentage="row.stepProgress || 0" :stroke-width="6" :show-text="false" />
              <span>{{ row.stepProgress || 0 }}%</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="耗时" width="140" align="center">
          <template #default="{ row }">{{ formatDuration(row.costTime) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="openSteps(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <pagination
        v-show="total > 0"
        v-model:page="query.pageNum"
        v-model:limit="query.pageSize"
        :total="total"
        :page-sizes="[10, 15, 20, 50]"
        @pagination="loadCases"
      />
    </el-card>


    <el-dialog v-model="stepsVisible" title="用例步骤详情" width="1100px">
      <div class="steps-dialog-header">
        <span class="steps-case-name">{{ caseInfo.caseName || '用例步骤详情' }}</span>
        <el-button type="primary" @click="openCaseLog(caseInfo)">查看日志</el-button>
      </div>
      <el-table v-loading="stepsLoading" :data="caseInfo.steps || []" border size="small">
        <el-table-column prop="stepNo" label="步骤序号" width="90" align="center" />
        <el-table-column prop="stepName" label="步骤名称" min-width="170" show-overflow-tooltip />
        <el-table-column prop="stepTypeLabel" label="类型" width="80" align="center" />
        <el-table-column prop="paramIn" label="入参" min-width="120" show-overflow-tooltip />
        <el-table-column prop="paramOut" label="出参" min-width="110" show-overflow-tooltip />
        <el-table-column prop="assertion" label="断言/校验" min-width="110" show-overflow-tooltip />
        <el-table-column prop="expectResult" label="预期结果" min-width="110" show-overflow-tooltip />
        <el-table-column prop="actualResult" label="实际结果" min-width="110" show-overflow-tooltip />
        <el-table-column label="返回信息" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ row.resultMessage || row.failPageData || 'None' }}</template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button type="primary" @click="stepsVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="logVisible" title="执行日志" width="760px">
      <div class="log-title">{{ logTitle }}</div>
      <pre class="log-content">{{ logContent || '暂无日志' }}</pre>
      <template #footer>
        <el-button type="primary" @click="logVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="configVisible" title="执行配置" width="640px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="任务名称" :span="2">{{ config.taskName || '-' }}</el-descriptions-item>
        <el-descriptions-item label="执行记录ID" :span="2">{{ config.recordId || '-' }}</el-descriptions-item>
        <el-descriptions-item label="被测环境">{{ envLabel(config.envId) }}</el-descriptions-item>
        <el-descriptions-item label="执行机">{{ formatAgents(config.agentIds) }}</el-descriptions-item>
        <el-descriptions-item label="单台执行并发数">{{ config.singleExecNumber ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="错误重跑次数">{{ config.errorRetryCount ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="超时时间">{{ config.timeOut ?? '-' }} 秒</el-descriptions-item>
        <el-descriptions-item label="执行人">{{ config.createBy || '-' }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button type="primary" @click="configVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestTaskExecutionDetail">
import { reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getExecutionCaseList,
  getExecutionCaseSteps,
  getExecutionConfig,
  getExecutionDetail,
  getMonitorSetDistribution,
  rerunExecution,
  updateExecutionStatus
} from '@/api/autotest/task'

const { proxy } = getCurrentInstance()
const route = useRoute()
const router = useRouter()

const recordId = ref(route.query.recordId || '')
const loading = ref(false)
const detail = reactive({
  recordId: '',
  taskId: '',
  taskName: '',
  taskStatus: 1,
  envId: '',
  startTime: '',
  endTime: '',
  costTime: 0,
  costTimeText: '',
  totalCase: 0,
  executedCount: 0,
  pendingCount: 0,
  successCount: 0,
  failCount: 0,
  errorCount: 0,
  progress: 0
})
const rows = ref([])
const total = ref(0)
const setOptions = ref([])
const query = reactive({ pageNum: 1, pageSize: 15, caseName: undefined, setId: undefined, resultStatus: undefined, agent: undefined })
const resultStatusOptions = [
  { label: '成功', value: 1 },
  { label: '失败', value: 2 },
  { label: '错误', value: 3 },
  { label: '待执行', value: 4 }
]
const envOptions = [
  { label: '测试环境', value: 'test' },
  { label: '预发环境', value: 'pre' },
  { label: '生产环境', value: 'prod' }
]

const stepsVisible = ref(false)
const stepsLoading = ref(false)
const caseInfo = reactive({ caseId: '', caseName: '', resultMessage: '', steps: [] })
const logVisible = ref(false)
const logTitle = ref('')
const logContent = ref('')
const configVisible = ref(false)
const config = reactive({})

function statusMeta(status) {
  const map = {
    1: { label: '待执行', type: 'info' },
    2: { label: '执行中', type: 'primary' },
    3: { label: '已完成', type: 'success' },
    4: { label: '已暂停', type: 'warning' }
  }
  return map[status] || { label: '未知', type: 'info' }
}

function goBack() {
  router.push('/project-implementation/automation-test/task')
}

function copyRecordId() {
  const value = detail.recordId || recordId.value
  if (value && navigator.clipboard?.writeText) {
    navigator.clipboard.writeText(value).then(() => proxy.$modal.msgSuccess('执行ID已复制'))
  }
}

function formatTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 19)
}

function formatDuration(seconds) {
  const total = Math.max(0, Number(seconds) || 0)
  const h = String(Math.floor(total / 3600)).padStart(2, '0')
  const m = String(Math.floor((total % 3600) / 60)).padStart(2, '0')
  const s = String(total % 60).padStart(2, '0')
  return `${h}时${m}分${s}秒`
}

function envLabel(envId) {
  return envOptions.find(item => item.value === envId)?.label || envId || '-'
}

function formatAgents(agentIds) {
  return String(agentIds || '').split(',').map(item => item.trim()).filter(Boolean).join('、') || '-'
}

function loadDetail() {
  if (!recordId.value) return
  loading.value = true
  Promise.all([
    getExecutionDetail(recordId.value),
    getMonitorSetDistribution(recordId.value)
  ])
    .then(([res, setRes]) => {
      Object.assign(detail, res.data || {})
      setOptions.value = (setRes.data || []).map(item => ({ setId: item.setId, setName: item.setName }))
    })
    .finally(() => {
      loading.value = false
    })
}

function loadCases() {
  if (!recordId.value) return
  loading.value = true
  getExecutionCaseList({ ...query, recordId: recordId.value })
    .then(res => {
      rows.value = res.rows || []
      total.value = res.total || 0
    })
    .finally(() => {
      loading.value = false
    })
}

function handleQuery() {
  query.pageNum = 1
  loadCases()
}

function resetQuery() {
  query.caseName = undefined
  query.setId = undefined
  query.resultStatus = undefined
  query.agent = undefined
  query.pageNum = 1
  loadCases()
}

function openSteps(row) {
  stepsVisible.value = true
  stepsLoading.value = true
  Object.assign(caseInfo, { caseId: row.caseId, caseName: row.caseName, resultMessage: row.resultMessage, steps: [] })
  getExecutionCaseSteps({ recordId: recordId.value, caseId: row.caseId })
    .then(res => {
      Object.assign(caseInfo, res.data || { steps: [] })
    })
    .finally(() => {
      stepsLoading.value = false
    })
}

function openCaseLog(item) {
  logTitle.value = item.caseName || caseInfo.caseName || '执行日志'
  const stepLogs = (caseInfo.steps || [])
    .filter(step => step.resultMessage)
    .map(step => `[${step.stepNo || step.stepName}] ${step.resultMessage}`)
    .join('\n')
  logContent.value = item.resultMessage || stepLogs || '暂无日志'
  logVisible.value = true
}

function openConfig() {
  getExecutionConfig(recordId.value).then(res => {
    Object.assign(config, res.data || {})
    configVisible.value = true
  })
}

function handleStatus(status, label) {
  proxy.$modal.confirm(`确认${label}当前执行吗？`).then(() => updateExecutionStatus(recordId.value, status)).then(() => {
    proxy.$modal.msgSuccess(`${label}成功`)
    loadDetail()
  })
}

function handleRerun() {
  proxy.$modal.confirm('确认重新执行当前任务吗？').then(() => rerunExecution(recordId.value)).then(res => {
    const newId = res.data?.recordId
    proxy.$modal.msgSuccess('已创建新的执行记录')
    if (newId) {
      router.push({ path: '/autotest/task/execution-detail', query: { recordId: newId } })
    }
  })
}

function refreshAll() {
  loadDetail()
  loadCases()
}

watch(
  () => route.query.recordId,
  value => {
    if (value && value !== recordId.value) {
      recordId.value = String(value)
      query.pageNum = 1
      refreshAll()
    }
  }
)

refreshAll()
</script>

<style scoped>
.exec-detail-page { width: 100%; box-sizing: border-box; padding: 16px; }
.summary-card { margin-bottom: 14px; }
.page-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.heading-left { display: flex; align-items: center; gap: 8px; }
.heading-bar { width: 3px; height: 16px; border-radius: 2px; background: var(--el-color-primary); }
.heading-title { font-size: 15px; font-weight: 600; color: var(--el-text-color-primary); }
.summary-header { display: flex; width: 100%; align-items: stretch; }
.title-area { flex: 0 0 33.3333%; width: 33.3333%; min-width: 0; box-sizing: border-box; padding-right: 24px; }
.task-title { display: flex; align-items: center; gap: 8px; font-size: 18px; font-weight: 700; margin-bottom: 8px; flex-wrap: wrap; }
.task-name-text { color: var(--el-text-color-primary); }
.meta-line { color: var(--el-text-color-secondary); font-size: 13px; line-height: 1.9; }
.meta-row { display: flex; gap: 36px; flex-wrap: wrap; }
.summary-center { flex: 0 0 33.3333%; width: 33.3333%; display: flex; align-items: center; justify-content: center; gap: 20px; padding: 4px 24px; border-left: 1px solid var(--el-border-color-lighter); border-right: 1px solid var(--el-border-color-lighter); min-width: 0; box-sizing: border-box; }
.progress-ring { text-align: center; }
.progress-label { margin-top: 2px; color: var(--el-text-color-secondary); font-size: 12px; }
.stat-block { display: flex; flex-direction: column; gap: 8px; }
.stat-row-top { display: flex; align-items: flex-start; gap: 26px; }
.stat-item { display: flex; flex-direction: column; align-items: flex-start; gap: 2px; min-width: 50px; }
.stat-item strong { font-size: 20px; line-height: 1.2; color: var(--el-text-color-primary); }
.stat-item span { color: var(--el-text-color-secondary); font-size: 12px; }
.stat-row-bottom { display: flex; gap: 16px; font-size: 12px; }
.success-text { color: #22c55e; }
.danger-text { color: #ef4444; }
.warning-text { color: #f59e0b; }
.action-buttons { flex: 0 0 33.3333%; width: 33.3333%; display: flex; align-items: flex-start; justify-content: flex-end; gap: 8px; flex-wrap: wrap; padding: 4px 0 4px 24px; min-width: 0; box-sizing: border-box; }
.config-button { background: #5b4b9a; border-color: #5b4b9a; }
.config-button:hover { background: #6a5ab0; border-color: #6a5ab0; }
.query-form { margin-bottom: 4px; }
.filter-bar { display: flex; align-items: center; gap: 0 12px; flex-wrap: wrap; }
.filter-bar .el-form-item { margin-right: 0; margin-bottom: 10px; }
.case-table { width: 100%; }
.step-progress { display: flex; align-items: center; gap: 6px; cursor: pointer; }
.step-progress .el-progress { flex: 1; }
.step-progress span { width: 38px; text-align: right; font-size: 12px; }
.steps-dialog-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.steps-case-name { font-size: 15px; font-weight: 600; }
.log-title { margin-bottom: 8px; font-weight: 600; }
.log-content { max-height: 420px; overflow: auto; margin: 0; padding: 12px; background: #f5f7fa; border-radius: 4px; font-size: 12px; white-space: pre-wrap; word-break: break-all; }
</style>
