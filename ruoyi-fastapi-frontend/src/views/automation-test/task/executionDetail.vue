<template>
  <div class="app-container exec-detail-page">
    <el-card shadow="never" class="summary-card">
      <div class="summary-header">
        <div class="title-area">
          <div class="task-title">
            <span>{{ detail.taskName || '执行详情' }}</span>
            <el-tag :type="statusMeta(detail.taskStatus).type" effect="light">{{ statusMeta(detail.taskStatus).label }}</el-tag>
          </div>
          <div class="meta-line">执行ID：{{ detail.recordId || recordId || '-' }}</div>
          <div class="meta-line">
            开始 {{ formatTime(detail.startTime) }}，结束 {{ formatTime(detail.endTime) }}，已耗时 {{ detail.costTimeText || formatDuration(detail.costTime) }}
          </div>
        </div>
        <div class="action-buttons">
          <el-button type="warning" plain :disabled="detail.taskStatus !== 2" @click="handleStatus(4, '暂停')">暂停</el-button>
          <el-button type="success" plain :disabled="detail.taskStatus !== 4" @click="handleStatus(2, '恢复')">恢复</el-button>
          <el-button type="danger" plain :disabled="![2, 4].includes(detail.taskStatus)" @click="handleStatus(3, '停止')">停止</el-button>
          <el-button type="warning" :disabled="detail.taskStatus !== 3" @click="handleRerun">重新执行</el-button>
          <el-button type="primary" @click="openConfig">执行配置</el-button>
        </div>
      </div>

      <div class="summary-body">
        <div class="progress-ring">
          <el-progress type="circle" :percentage="detail.progress || 0" :width="110" :stroke-width="9" />
          <div class="progress-label">总进度</div>
        </div>
        <div class="stat-group">
          <div class="stat-item"><span>总用例</span><strong>{{ detail.totalCase || 0 }}</strong></div>
          <div class="stat-item"><span>已执行</span><strong>{{ detail.executedCount || 0 }}</strong></div>
          <div class="stat-item"><span>未执行</span><strong>{{ detail.pendingCount || 0 }}</strong></div>
        </div>
        <div class="stat-group">
          <div class="stat-item success"><span>成功</span><strong>{{ detail.successCount || 0 }}</strong></div>
          <div class="stat-item danger"><span>失败</span><strong>{{ detail.failCount || 0 }}</strong></div>
          <div class="stat-item warning"><span>错误</span><strong>{{ detail.errorCount || 0 }}</strong></div>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" class="list-card">
      <el-form :inline="true" :model="query" class="query-form">
        <el-form-item label="用例名称">
          <el-input v-model="query.caseName" clearable placeholder="请输入用例名称" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item label="执行集">
          <el-select v-model="query.setId" clearable placeholder="请选择执行集" style="width: 220px">
            <el-option v-for="item in setOptions" :key="item.setId" :label="item.setName" :value="item.setId" />
          </el-select>
        </el-form-item>
        <el-form-item label="用例状态">
          <el-select v-model="query.resultStatus" clearable placeholder="请选择状态" style="width: 130px">
            <el-option v-for="item in resultStatusOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="执行机">
          <el-input v-model="query.agent" clearable placeholder="请输入执行机" style="width: 150px" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
          <el-button icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="loading" :data="rows" border>
        <el-table-column type="selection" width="50" align="center" />
        <el-table-column prop="caseName" label="用例名称" min-width="240" show-overflow-tooltip>
          <template #default="{ row }">
            <el-button link type="primary" @click="openSteps(row)">{{ row.caseName || row.caseId }}</el-button>
          </template>
        </el-table-column>
        <el-table-column prop="setName" label="所属执行集" min-width="180" show-overflow-tooltip />
        <el-table-column label="执行机" width="130" show-overflow-tooltip>
          <template #default="{ row }">{{ row.agentAddress || row.agentId || '-' }}</template>
        </el-table-column>
        <el-table-column label="用例状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="statusMeta(row.resultStatus).type">{{ statusMeta(row.resultStatus).label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="步骤进度" width="150" align="center">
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
        <el-table-column label="操作" width="200" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="openSteps(row)">查看详情</el-button>
            <el-button link type="primary" @click="openCaseLog(row)">查看日志</el-button>
            <el-button link type="primary" @click="proxy.$modal.msg('单用例重跑功能待接入')">重跑</el-button>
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
.exec-detail-page { padding: 16px; }
.summary-card { margin-bottom: 14px; }
.summary-header { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.task-title { display: flex; align-items: center; gap: 10px; font-size: 18px; font-weight: 700; margin-bottom: 8px; }
.meta-line { color: var(--el-text-color-secondary); font-size: 13px; line-height: 1.8; }
.action-buttons { display: flex; align-items: flex-start; gap: 8px; flex-wrap: wrap; }
.summary-body { display: flex; align-items: center; gap: 40px; margin-top: 18px; padding-top: 16px; border-top: 1px solid var(--el-border-color-lighter); flex-wrap: wrap; }
.progress-ring { text-align: center; }
.progress-label { margin-top: 6px; color: var(--el-text-color-secondary); font-size: 13px; }
.stat-group { display: flex; gap: 28px; }
.stat-item { display: flex; flex-direction: column; gap: 6px; align-items: center; min-width: 62px; }
.stat-item span { color: var(--el-text-color-secondary); font-size: 13px; }
.stat-item strong { font-size: 22px; }
.stat-item.success strong { color: #22c55e; }
.stat-item.danger strong { color: #ef4444; }
.stat-item.warning strong { color: #f59e0b; }
.query-form { margin-bottom: 4px; }
.step-progress { display: flex; align-items: center; gap: 6px; cursor: pointer; }
.step-progress .el-progress { flex: 1; }
.step-progress span { width: 38px; text-align: right; font-size: 12px; }
.steps-dialog-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.steps-case-name { font-size: 15px; font-weight: 600; }
.log-title { margin-bottom: 8px; font-weight: 600; }
.log-content { max-height: 420px; overflow: auto; margin: 0; padding: 12px; background: #f5f7fa; border-radius: 4px; font-size: 12px; white-space: pre-wrap; word-break: break-all; }
</style>
