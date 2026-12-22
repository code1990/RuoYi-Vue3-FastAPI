<template>
  <div class="monitor-page">
    <div class="monitor-header">
      <div>
        <div class="monitor-title">任务执行监控</div>
        <div class="monitor-subtitle">{{ overview.taskName || '未获取到任务' }}</div>
      </div>
      <div class="monitor-status">
        <el-tag :type="statusMeta(overview.taskStatus).type" effect="dark" round>
          {{ statusMeta(overview.taskStatus).label }}
        </el-tag>
        <span class="monitor-clock">{{ currentTime }}</span>
        <el-button link class="refresh-link" @click="refreshAll">刷新</el-button>
      </div>
    </div>

    <div class="metric-grid">
      <div v-for="card in metricCards" :key="card.label" class="metric-card">
        <div class="metric-label">{{ card.label }}</div>
        <div class="metric-value">{{ card.value }}</div>
        <div v-if="card.sub" class="metric-sub">{{ card.sub }}</div>
      </div>
    </div>

    <div v-if="!overview.recordId" class="no-record-tip">
      <el-empty description="暂无执行记录，请先在任务列表中执行任务" />
    </div>

    <div class="panel-grid">
      <div class="panel">
        <div class="panel-title">执行效率趋势</div>
        <div ref="efficiencyRef" class="chart-box" />
        <div v-if="!efficiency.length" class="empty-tip">暂无数据</div>
      </div>

      <div class="panel">
        <div class="panel-title">执行结果分布</div>
        <div ref="distributionRef" class="chart-box" />
        <div v-if="!distribution.total" class="empty-tip">暂无数据</div>
      </div>

      <div class="panel">
        <div class="panel-title">执行机资源监控</div>
        <div v-if="agents.length" class="agent-list">
          <div v-for="agent in agents" :key="agent.agentId" class="agent-item">
            <div class="agent-head">
              <span>{{ agent.name }}</span>
              <el-tag size="small" :type="agent.online ? 'success' : 'danger'">{{ agent.online ? '在线' : '离线' }}</el-tag>
            </div>
            <div class="agent-row"><span>CPU</span><span>{{ agent.cpuPercent ?? 0 }}%</span></div>
            <el-progress :percentage="agent.cpuPercent ?? 0" :stroke-width="6" :show-text="false" color="#22c55e" />
            <div class="agent-row"><span>内存</span><span>{{ agent.memoryPercent ?? 0 }}%</span></div>
            <el-progress :percentage="agent.memoryPercent ?? 0" :stroke-width="6" :show-text="false" color="#38bdf8" />
          </div>
        </div>
        <div v-else class="empty-tip">暂无数据</div>
      </div>

      <div class="panel">
        <div class="panel-title">执行集分布</div>
        <div ref="setRef" class="chart-box" />
        <div v-if="!setDistribution.length" class="empty-tip">暂无数据</div>
      </div>

      <div class="panel">
        <div class="panel-title">代码覆盖率</div>
        <div class="coverage-tabs">
          <el-button v-for="item in coverageTabs" :key="item.value" size="small" :type="coverageTab === item.value ? 'primary' : 'default'" @click="coverageTab = item.value">{{ item.label }}</el-button>
        </div>
        <el-empty description="暂无覆盖率数据" :image-size="60" />
      </div>

      <div class="panel">
        <div class="panel-title">告警&异常</div>
        <div v-if="alarms.length" class="alarm-list">
          <div v-for="alarm in alarms" :key="alarm.id" class="alarm-item">
            <div class="alarm-info">{{ alarm.alarmInfo }}</div>
            <div class="alarm-time">{{ formatTime(alarm.createTime) }}</div>
          </div>
        </div>
        <div v-else class="empty-tip">暂无数据</div>
      </div>

      <div class="panel">
        <div class="panel-title">用例执行结果</div>
        <div class="case-tabs">
          <el-button v-for="tab in caseTabs" :key="tab.label" size="small" :type="caseResultStatus === tab.value ? 'primary' : 'default'" @click="switchCaseTab(tab.value)">{{ tab.label }}</el-button>
        </div>
        <div v-if="caseRows.length" class="case-list">
          <div v-for="item in caseRows" :key="item.id" class="case-item" @click="showCaseDetail(item)">
            <span class="case-icon" :class="`status-${item.resultStatus}`">{{ resultIcon(item.resultStatus) }}</span>
            <span class="case-time">{{ formatTime(item.endTime || item.startTime) }}</span>
            <el-tag size="small" effect="dark" class="case-agent">{{ item.agentId || '默认执行机' }}执行机</el-tag>
            <span class="case-name">{{ item.caseName || item.caseId }}</span>
          </div>
        </div>
        <div v-else class="empty-tip">暂无数据</div>
        <pagination
          v-show="caseTotal > caseQuery.pageSize"
          v-model:page="caseQuery.pageNum"
          v-model:limit="caseQuery.pageSize"
          :total="caseTotal"
          @pagination="loadCaseResults"
        />
      </div>

      <div class="panel">
        <div class="panel-title">动态执行日志</div>
        <div v-if="logs.length" class="log-list">
          <div v-for="(log, index) in logs" :key="index" class="log-item">
            <span class="log-time">{{ formatTime(log.time) }}</span>
            <span class="log-message">{{ log.message }}</span>
          </div>
        </div>
        <div v-else class="empty-tip">暂无数据</div>
      </div>
    </div>

    <el-dialog v-model="caseDetailVisible" title="用例执行详情" width="680px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="用例名称" :span="2">{{ caseDetail.caseName }}</el-descriptions-item>
        <el-descriptions-item label="结果状态">{{ statusMeta(caseDetail.resultStatus).label }}</el-descriptions-item>
        <el-descriptions-item label="执行耗时">{{ formatDuration(caseDetail.costTime) }}</el-descriptions-item>
        <el-descriptions-item label="执行机">{{ caseDetail.agentId || '-' }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ formatTime(caseDetail.endTime) }}</el-descriptions-item>
      </el-descriptions>
      <div class="detail-log-title">执行日志</div>
      <pre class="detail-log">{{ caseDetail.resultMessage || '暂无日志' }}</pre>
      <template #footer><el-button type="primary" @click="caseDetailVisible = false">关闭</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestTaskMonitor">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import {
  getMonitorAgentResources,
  getMonitorAlarms,
  getMonitorCaseResults,
  getMonitorEfficiency,
  getMonitorLogs,
  getMonitorOverview,
  getMonitorResultDistribution,
  getMonitorSetDistribution
} from '@/api/autotest/task'

const route = useRoute()
const recordId = ref(route.query.recordId || '')
const taskId = ref(route.query.taskId || '')
const projectId = ref(route.query.projectId || '')

const overview = reactive({
  recordId: null,
  taskId: '',
  taskName: '',
  taskStatus: 1,
  totalCase: 0,
  runningCount: 0,
  pendingCount: 0,
  successCount: 0,
  failCount: 0,
  errorCount: 0,
  avgStepCost: 0,
  avgCaseCost: 0,
  elapsedSeconds: 0,
  elapsedText: '00时00分00秒',
  remainingSeconds: 0,
  remainingText: '00时00分00秒'
})
const efficiency = ref([])
const distribution = reactive({ success: 0, fail: 0, error: 0, pending: 0, total: 0, successRate: 0 })
const agents = ref([])
const setDistribution = ref([])
const alarms = ref([])
const caseRows = ref([])
const caseTotal = ref(0)
const caseQuery = reactive({ pageNum: 1, pageSize: 20, resultStatus: undefined })
const caseResultStatus = ref(null)
const caseTabs = [
  { label: '全部', value: null },
  { label: '成功', value: 1 },
  { label: '失败', value: 2 },
  { label: '错误', value: 3 }
]
const logs = ref([])
const coverageTabs = [
  { label: '全量', value: 'all' },
  { label: '增量', value: 'increment' },
  { label: '系统模块', value: 'system' },
  { label: '应用系统', value: 'app' }
]
const coverageTab = ref('system')
const currentTime = ref('')
const caseDetailVisible = ref(false)
const caseDetail = ref({})

const efficiencyRef = ref()
const distributionRef = ref()
const setRef = ref()
let efficiencyChart
let distributionChart
let setChart
let clockTimer
let pollTimer

const metricCards = computed(() => [
  { label: '总用例数', value: overview.totalCase ?? 0 },
  { label: '执行中', value: overview.runningCount ?? 0 },
  { label: '未执行', value: overview.pendingCount ?? 0 },
  { label: '平均步骤耗时', value: `${overview.avgStepCost ?? 0}s` },
  { label: '平均用例耗时', value: `${overview.avgCaseCost ?? 0}s` },
  { label: '已执行耗时', value: overview.elapsedText || '00时00分00秒' },
  { label: '预计剩余', value: overview.remainingText || '00时00分00秒' }
])

function statusMeta(status) {
  const map = {
    1: { label: '待执行', type: 'warning' },
    2: { label: '执行中', type: 'primary' },
    3: { label: '执行完成', type: 'success' },
    4: { label: '已暂停', type: 'info' }
  }
  return map[status] || { label: '待执行', type: 'info' }
}

function resultIcon(status) {
  return status === 1 ? '✓' : status === 2 ? '✕' : status === 3 ? '!' : '…'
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

function tickClock() {
  const now = new Date()
  currentTime.value = [now.getHours(), now.getMinutes(), now.getSeconds()].map(v => String(v).padStart(2, '0')).join(':')
}

function renderCharts() {
  if (efficiencyRef.value) {
    efficiencyChart ||= echarts.init(efficiencyRef.value)
    efficiencyChart.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      grid: { left: 40, right: 20, top: 30, bottom: 30 },
      xAxis: { type: 'category', data: efficiency.value.map(item => item.time), axisLabel: { color: '#94a3b8' }, axisLine: { lineStyle: { color: '#334155' } } },
      yAxis: { type: 'value', axisLabel: { color: '#94a3b8' }, splitLine: { lineStyle: { color: '#1e293b' } } },
      series: [{ name: '完成用例数', type: 'line', smooth: true, data: efficiency.value.map(item => item.count), areaStyle: { color: 'rgba(56, 189, 248, 0.18)' }, lineStyle: { color: '#38bdf8' }, itemStyle: { color: '#38bdf8' } }]
    }, true)
  }
  if (distributionRef.value) {
    distributionChart ||= echarts.init(distributionRef.value)
    distributionChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: 0, textStyle: { color: '#94a3b8' } },
      series: [{
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['50%', '45%'],
        label: { color: '#e2e8f0', formatter: '{b}: {c}' },
        data: [
          { name: '成功', value: distribution.success, itemStyle: { color: '#22c55e' } },
          { name: '失败', value: distribution.fail, itemStyle: { color: '#ef4444' } },
          { name: '错误', value: distribution.error, itemStyle: { color: '#f59e0b' } },
          { name: '未执行', value: distribution.pending, itemStyle: { color: '#64748b' } }
        ]
      }]
    }, true)
  }
  if (setRef.value) {
    setChart ||= echarts.init(setRef.value)
    setChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { top: 0, textStyle: { color: '#94a3b8' } },
      grid: { left: 40, right: 20, top: 36, bottom: 50 },
      xAxis: { type: 'category', data: setDistribution.value.map(item => item.setName), axisLabel: { color: '#94a3b8', interval: 0, rotate: 12, width: 100, overflow: 'truncate' }, axisLine: { lineStyle: { color: '#334155' } } },
      yAxis: { type: 'value', axisLabel: { color: '#94a3b8' }, splitLine: { lineStyle: { color: '#1e293b' } } },
      series: [
        { name: '成功', type: 'bar', stack: 'total', data: setDistribution.value.map(item => item.success), itemStyle: { color: '#22c55e' } },
        { name: '失败', type: 'bar', stack: 'total', data: setDistribution.value.map(item => item.fail), itemStyle: { color: '#ef4444' } },
        { name: '错误', type: 'bar', stack: 'total', data: setDistribution.value.map(item => item.error), itemStyle: { color: '#f59e0b' } },
        { name: '未执行', type: 'bar', stack: 'total', data: setDistribution.value.map(item => item.pending), itemStyle: { color: '#64748b' } }
      ]
    }, true)
  }
}

async function loadCaseResults() {
  const rid = recordId.value || overview.recordId
  if (!rid) {
    caseRows.value = []
    caseTotal.value = 0
    return
  }
  const res = await getMonitorCaseResults({
    recordId: rid,
    resultStatus: caseResultStatus.value ?? undefined,
    pageNum: caseQuery.pageNum,
    pageSize: caseQuery.pageSize
  })
  caseRows.value = res.rows || []
  caseTotal.value = res.total || 0
}

function switchCaseTab(value) {
  caseResultStatus.value = value
  caseQuery.pageNum = 1
  loadCaseResults()
}

function showCaseDetail(item) {
  caseDetail.value = item
  caseDetailVisible.value = true
}

async function refreshAll() {
  const res = await getMonitorOverview({
    ...(recordId.value ? { recordId: recordId.value } : {}),
    ...(taskId.value ? { taskId: taskId.value } : {})
  })
  Object.assign(overview, res.data || {})
  if (overview.recordId) recordId.value = overview.recordId
  const rid = recordId.value || overview.recordId
  if (!rid) {
    efficiency.value = []
    Object.assign(distribution, { success: 0, fail: 0, error: 0, pending: 0, total: 0, successRate: 0 })
    agents.value = []
    setDistribution.value = []
    alarms.value = []
    caseRows.value = []
    logs.value = []
    await nextTick()
    renderCharts()
    return
  }
  const [eff, dist, agentRes, setDist, alarmRes, _, logRes] = await Promise.all([
    getMonitorEfficiency(rid),
    getMonitorResultDistribution(rid),
    getMonitorAgentResources({ recordId: rid, ...(taskId.value ? { taskId: taskId.value } : {}) }),
    getMonitorSetDistribution(rid),
    getMonitorAlarms(rid),
    loadCaseResults(),
    getMonitorLogs(rid)
  ])
  efficiency.value = eff.data || []
  Object.assign(distribution, dist.data || {})
  agents.value = agentRes.data?.agents || []
  setDistribution.value = setDist.data || []
  alarms.value = alarmRes.data || []
  logs.value = logRes.data || []
  await nextTick()
  renderCharts()
  if (overview.taskStatus === 3) {
    stopPolling()
  }
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = undefined
  }
}

function onResize() {
  efficiencyChart?.resize()
  distributionChart?.resize()
  setChart?.resize()
}

onMounted(async () => {
  tickClock()
  clockTimer = setInterval(tickClock, 1000)
  await refreshAll()
  pollTimer = setInterval(() => refreshAll().catch(() => {}), 5000)
  window.addEventListener('resize', onResize)
})

onBeforeUnmount(() => {
  clearInterval(clockTimer)
  stopPolling()
  window.removeEventListener('resize', onResize)
  efficiencyChart?.dispose()
  distributionChart?.dispose()
  setChart?.dispose()
})
</script>

<style scoped>
.monitor-page { width: 100%; min-height: 100vh; box-sizing: border-box; padding: 18px; background: #0b1220; color: #e2e8f0; }
.monitor-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.monitor-title { font-size: 22px; font-weight: 700; }
.monitor-subtitle { margin-top: 4px; color: #94a3b8; font-size: 13px; }
.monitor-status { display: flex; align-items: center; gap: 12px; }
.monitor-clock { color: #cbd5e1; font-variant-numeric: tabular-nums; }
.refresh-link { color: #38bdf8; }
.metric-grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 12px; margin-bottom: 14px; }
.metric-card { padding: 12px; border: 1px solid #1e293b; border-radius: 8px; background: #111a2e; }
.metric-label { color: #94a3b8; font-size: 12px; }
.metric-value { margin-top: 8px; font-size: 22px; font-weight: 700; color: #f8fafc; word-break: break-all; }
.metric-sub { margin-top: 4px; color: #64748b; font-size: 12px; }
.no-record-tip { margin: 10px 0 16px; padding: 12px; border: 1px dashed #334155; border-radius: 8px; color: #94a3b8; }
.panel-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.panel { position: relative; min-height: 280px; padding: 14px; border: 1px solid #1e293b; border-radius: 8px; background: #111a2e; }
.panel-title { margin-bottom: 10px; font-size: 14px; font-weight: 600; color: #f1f5f9; }
.chart-box { width: 100%; height: 230px; }
.empty-tip { position: absolute; inset: 70px 0 0; display: flex; align-items: center; justify-content: center; color: #64748b; font-size: 13px; pointer-events: none; }
.agent-list { display: grid; gap: 10px; max-height: 250px; overflow: auto; }
.agent-item { padding: 10px; border: 1px solid #1e293b; border-radius: 6px; background: #0f172a; }
.agent-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; font-weight: 600; }
.agent-row { display: flex; justify-content: space-between; margin: 6px 0 4px; color: #94a3b8; font-size: 12px; }
.coverage-tabs, .case-tabs { display: flex; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
.coverage-tabs :deep(.el-button--default), .case-tabs :deep(.el-button--default) { background: #0f172a; color: #cbd5e1; border-color: #334155; }
.alarm-list, .log-list, .case-list { max-height: 238px; overflow: auto; display: grid; gap: 8px; }
.alarm-item { padding: 8px; border: 1px solid #7f1d1d; border-radius: 6px; background: rgba(127, 29, 29, 0.18); }
.alarm-info { color: #fecaca; font-size: 13px; }
.alarm-time { margin-top: 4px; color: #94a3b8; font-size: 12px; }
.case-item { display: flex; align-items: center; gap: 8px; padding: 6px 8px; border-radius: 6px; background: #0f172a; cursor: pointer; }
.case-item:hover { background: #17233b; }
.case-icon { width: 18px; height: 18px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 11px; color: #052e16; background: #22c55e; flex-shrink: 0; }
.case-icon.status-2 { background: #ef4444; color: #fff; }
.case-icon.status-3 { background: #f59e0b; color: #fff; }
.case-icon.status-4 { background: #64748b; color: #fff; }
.case-time { color: #94a3b8; font-size: 12px; flex-shrink: 0; }
.case-agent { flex-shrink: 0; }
.case-name { color: #e2e8f0; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.log-item { display: flex; gap: 8px; padding: 4px 0; border-bottom: 1px dashed #1e293b; font-size: 12px; }
.log-time { color: #64748b; flex-shrink: 0; }
.log-message { color: #cbd5e1; white-space: pre-wrap; word-break: break-all; }
.detail-log-title { margin: 14px 0 6px; font-weight: 600; }
.detail-log { max-height: 280px; overflow: auto; margin: 0; padding: 10px; background: #f5f7fa; border-radius: 4px; font-size: 12px; white-space: pre-wrap; }
.monitor-page :deep(.el-empty__description p) { color: #64748b; }
.monitor-page :deep(.el-pagination) { --el-pagination-bg-color: #0f172a; --el-pagination-text-color: #cbd5e1; --el-pagination-button-bg-color: #0f172a; }
</style>
