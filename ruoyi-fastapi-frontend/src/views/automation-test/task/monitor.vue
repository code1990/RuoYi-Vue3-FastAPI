<template>
  <div class="monitor-page">
    <div class="monitor-header">
      <div class="monitor-title-wrap">
        <span class="monitor-title-icon"><el-icon><Monitor /></el-icon></span>
        <span class="monitor-title">任务执行监控</span>
        <span class="header-divider">|</span>
        <span class="monitor-subtitle">{{ overview.taskName || '未获取到任务' }}</span>
      </div>
      <div class="monitor-status">
        <span class="status-pill" :class="`status-${overview.taskStatus}`">
          <i class="status-dot" />{{ statusMeta(overview.taskStatus).label }}
        </span>
        <span class="monitor-clock">{{ currentTime }}</span>
      </div>
    </div>

    <div class="metric-grid">
      <div v-for="card in metricCards" :key="card.label" class="metric-card" :class="`accent-${card.color}`">
        <div class="metric-icon"><el-icon><component :is="card.icon" /></el-icon></div>
        <div class="metric-content">
          <div class="metric-label">{{ card.label }}</div>
          <div class="metric-value">{{ card.value }}</div>
        </div>
      </div>
    </div>

    <div v-if="!overview.recordId" class="no-record-tip">
      <el-empty description="暂无执行记录，请先在任务列表中执行任务" />
    </div>

    <div class="monitor-grid">
      <div class="panel panel-efficiency">
        <div class="panel-title">执行效率趋势</div>
        <div ref="efficiencyRef" class="chart-box chart-large" />
        <div v-if="!efficiency.length" class="panel-empty">暂无数据</div>
      </div>

      <div class="panel panel-result">
        <div class="panel-title">执行结果分布</div>
        <div class="donut-wrap">
          <div ref="distributionRef" class="chart-box chart-large" />
          <div class="donut-center">
            <strong>{{ distribution.total }}</strong>
            <span>已完成</span>
          </div>
          <div class="donut-total">总计: {{ distribution.total }} ({{ distribution.successRate }}%)</div>
        </div>
        <div v-if="!distribution.total" class="panel-empty">暂无数据</div>
      </div>

      <div class="panel panel-agents">
        <div class="panel-title">执行机资源监控</div>
        <div v-if="agents.length" class="agent-list">
          <div v-for="agent in agents" :key="agent.agentId" class="agent-item">
            <div class="agent-head">
              <span class="agent-name"><i class="status-dot online" />{{ agent.name }}</span>
              <span class="agent-ratio">0/5</span>
            </div>
            <div class="agent-row"><span>CPU</span><span>{{ agent.cpuPercent ?? 0 }}%</span></div>
            <el-progress :percentage="agent.cpuPercent ?? 0" :stroke-width="6" :show-text="false" color="#4f8cff" />
            <div class="agent-row"><span>内存</span><span>{{ agent.memoryPercent ?? 0 }}%</span></div>
            <el-progress :percentage="agent.memoryPercent ?? 0" :stroke-width="6" :show-text="false" color="#8b7cf6" />
          </div>
        </div>
        <div v-else class="panel-empty">暂无数据</div>
      </div>

      <div class="panel panel-set">
        <div class="panel-title">执行集分布</div>
        <div ref="setRef" class="chart-box" />
        <div v-if="!setDistribution.length" class="panel-empty">暂无数据</div>
      </div>

      <div class="panel panel-taskinfo">
        <div class="panel-title">任务信息</div>
        <div class="task-info-panel">
          <div class="info-section-title">基本信息</div>
          <div class="info-grid">
            <div class="info-item full"><span class="info-label">任务名称</span><span class="info-value">{{ overview.taskName || '-' }}</span></div>
            <div class="info-item"><span class="info-label">任务状态</span><span class="info-value"><span class="status-pill inline" :class="`status-${overview.taskStatus}`"><i class="status-dot" />{{ statusMeta(overview.taskStatus).label }}</span></span></div>
            <div class="info-item"><span class="info-label">执行ID</span><span class="info-value mono">{{ overview.recordId || recordId || '-' }}</span></div>
            <div class="info-item"><span class="info-label">任务ID</span><span class="info-value mono">{{ overview.taskId || taskId || '-' }}</span></div>
            <div class="info-item"><span class="info-label">被测环境</span><span class="info-value">{{ envLabel(taskConfig.envId) }}</span></div>
            <div class="info-item"><span class="info-label">执行机</span><span class="info-value">{{ formatAgents(taskConfig.agentIds) }}</span></div>
            <div class="info-item"><span class="info-label">执行人</span><span class="info-value">{{ taskConfig.createBy || '-' }}</span></div>
          </div>
          <div class="info-section-title">执行参数</div>
          <div class="info-grid">
            <div class="info-item"><span class="info-label">单台执行并发数</span><span class="info-value">{{ taskConfig.singleExecNumber ?? '-' }}</span></div>
            <div class="info-item"><span class="info-label">错误重跑次数</span><span class="info-value">{{ taskConfig.errorRetryCount ?? '-' }}</span></div>
            <div class="info-item"><span class="info-label">超时时间</span><span class="info-value">{{ taskConfig.timeOut != null ? `${taskConfig.timeOut} 秒` : '-' }}</span></div>
            <div class="info-item"><span class="info-label">总用例数</span><span class="info-value">{{ overview.totalCase ?? 0 }}</span></div>
          </div>
          <div class="info-section-title">时间信息</div>
          <div class="info-grid">
            <div class="info-item"><span class="info-label">开始时间</span><span class="info-value">{{ formatTime(detailStartTime()) }}</span></div>
            <div class="info-item"><span class="info-label">结束时间</span><span class="info-value">{{ detailEndTime() ? formatTime(detailEndTime()) : '-' }}</span></div>
            <div class="info-item"><span class="info-label">已耗时</span><span class="info-value">{{ overview.elapsedText || '00时00分00秒' }}</span></div>
            <div class="info-item"><span class="info-label">预计剩余</span><span class="info-value">{{ overview.remainingText || '00时00分00秒' }}</span></div>
          </div>
        </div>
      </div>

      <div class="panel panel-alarm">
        <div class="panel-title">告警&异常</div>
        <div v-if="alarms.length" class="alarm-list">
          <div v-for="alarm in alarms" :key="alarm.id" class="alarm-item">
            <div class="alarm-info">{{ alarm.alarmInfo }}</div>
            <div class="alarm-time">{{ formatTime(alarm.createTime) }}</div>
          </div>
        </div>
        <div v-else class="panel-empty">暂无数据</div>
      </div>

      <div class="panel panel-case">
        <div class="panel-title">用例执行结果</div>
        <div class="sub-tabs">
          <span
            v-for="tab in caseTabs"
            :key="tab.label"
            class="sub-tab"
            :class="{ active: caseResultStatus === tab.value }"
            @click="switchCaseTab(tab.value)"
          >{{ tab.label }}</span>
        </div>
        <div v-if="caseRows.length" class="case-list">
          <div v-for="item in caseRows" :key="item.id" class="case-item" @click="showCaseDetail(item)">
            <span class="case-icon" :class="`status-${item.resultStatus}`">{{ resultIcon(item.resultStatus) }}</span>
            <span class="case-time">{{ formatShortTime(item.endTime || item.startTime) }}</span>
            <span class="case-agent-tag">[{{ item.agentId || '默认' }}执行机]</span>
            <span class="case-name">{{ item.caseName || item.caseId }}</span>
          </div>
        </div>
        <div v-else class="panel-empty">暂无数据</div>
        <pagination
          v-show="caseTotal > caseQuery.pageSize"
          v-model:page="caseQuery.pageNum"
          v-model:limit="caseQuery.pageSize"
          :total="caseTotal"
          @pagination="loadCaseResults"
        />
      </div>

      <div class="panel panel-log">
        <div class="panel-title">动态执行日志</div>
        <div class="sub-tabs"><span class="sub-tab active">全部</span></div>
        <div v-if="logs.length" class="log-list">
          <div v-for="(log, index) in logs" :key="index" class="log-item">
            <span class="log-time">{{ formatShortTime(log.time) }}</span>
            <span class="log-message">{{ log.message }}</span>
          </div>
        </div>
        <div v-else class="panel-empty">暂无数据</div>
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
import { DataAnalysis, Finished, Monitor, Stopwatch, Tickets, Timer, Warning } from '@element-plus/icons-vue'
import {
  getExecutionConfig,
  getExecutionDetail,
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
const currentTime = ref('')
const caseDetailVisible = ref(false)
const caseDetail = ref({})
const taskConfig = reactive({ envId: '', agentIds: '', singleExecNumber: null, errorRetryCount: null, timeOut: null, createBy: '', createTime: null })
const monitorDetail = ref({})

const efficiencyRef = ref()
const distributionRef = ref()
const setRef = ref()
let efficiencyChart
let distributionChart
let setChart
let clockTimer
let pollTimer

const metricCards = computed(() => [
  { label: '总用例数', value: overview.totalCase ?? 0, icon: Tickets, color: 'blue' },
  { label: '执行中', value: overview.runningCount ?? 0, icon: Timer, color: 'purple' },
  { label: '未执行', value: overview.pendingCount ?? 0, icon: Warning, color: 'orange' },
  { label: '平均步骤耗时', value: `${overview.avgStepCost ?? 0}s`, icon: Stopwatch, color: 'blue' },
  { label: '平均用例耗时', value: `${overview.avgCaseCost ?? 0}s`, icon: DataAnalysis, color: 'purple' },
  { label: '已执行耗时', value: overview.elapsedText || '00时00分00秒', icon: Finished, color: 'green' },
  { label: '预计剩余', value: overview.remainingText || '00时00分00秒', icon: Timer, color: 'blue' }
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

function envLabel(envId) {
  const map = { test: '测试环境', pre: '预发环境', prod: '生产环境' }
  return map[envId] || envId || '-'
}

function formatAgents(agentIds) {
  const list = String(agentIds || '').split(',').map(item => item.trim()).filter(Boolean)
  return list.length ? list.map(item => `${item}执行机`).join('、') : '-'
}

function detailStartTime() {
  return monitorDetail.value.startTime || ''
}

function detailEndTime() {
  return monitorDetail.value.endTime || ''
}

function formatTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 19)
}

function formatShortTime(value) {
  if (!value) return '-'
  const text = String(value).replace('T', ' ')
  return text.length >= 19 ? text.slice(11, 19) : text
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
      tooltip: { trigger: 'axis', backgroundColor: 'rgba(15,23,42,0.92)', borderColor: '#334155', textStyle: { color: '#e2e8f0' } },
      grid: { left: 42, right: 18, top: 24, bottom: 28 },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: efficiency.value.map(item => item.time),
        axisLabel: { color: '#9aa9c2', fontSize: 11 },
        axisLine: { lineStyle: { color: '#334155' } },
        splitLine: { show: false }
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLabel: { color: '#9aa9c2', fontSize: 11 },
        splitLine: { lineStyle: { color: 'rgba(71,85,105,0.28)' } }
      },
      series: [{
        name: '完成用例数',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        data: efficiency.value.map(item => item.count),
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(59, 130, 246, 0.35)' },
            { offset: 1, color: 'rgba(59, 130, 246, 0.02)' }
          ])
        },
        lineStyle: { color: '#3b82f6', width: 2 },
        itemStyle: { color: '#60a5fa', borderColor: '#1d4ed8', borderWidth: 1 }
      }]
    }, true)
  }
  if (distributionRef.value) {
    distributionChart ||= echarts.init(distributionRef.value)
    distributionChart.setOption({
      tooltip: { trigger: 'item' },
      legend: {
        orient: 'vertical',
        right: '8%',
        top: '16%',
        icon: 'rect',
        itemWidth: 12,
        itemHeight: 12,
        itemGap: 20,
        textStyle: { color: '#cbd5e1', fontSize: 12 }
      },
      series: [{
        type: 'pie',
        radius: ['48%', '68%'],
        center: ['32%', '56%'],
        avoidLabelOverlap: false,
        label: { show: false },
        labelLine: { show: false },
        data: [
          { name: '成功', value: distribution.success, itemStyle: { color: '#22c55e' } },
          { name: '失败', value: distribution.fail, itemStyle: { color: '#ef4444' } },
          { name: '错误', value: distribution.error, itemStyle: { color: '#f59e0b' } }
        ]
      }]
    }, true)
  }
  if (setRef.value) {
    setChart ||= echarts.init(setRef.value)
    setChart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { top: 0, right: 4, itemWidth: 10, itemHeight: 10, textStyle: { color: '#94a3b8', fontSize: 11 } },
      grid: { left: 42, right: 16, top: 36, bottom: 54 },
      xAxis: {
        type: 'category',
        data: setDistribution.value.map(item => item.setName),
        axisLabel: { color: '#9aa9c2', fontSize: 11, interval: 0, rotate: 12, width: 100, overflow: 'truncate' },
        axisLine: { lineStyle: { color: '#334155' } }
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLabel: { color: '#9aa9c2', fontSize: 11 },
        splitLine: { lineStyle: { color: 'rgba(71,85,105,0.28)' } }
      },
      series: [
        { name: '成功', type: 'bar', barWidth: 22, stack: 'total', data: setDistribution.value.map(item => item.success), itemStyle: { color: '#22c55e' } },
        { name: '失败', type: 'bar', barWidth: 22, stack: 'total', data: setDistribution.value.map(item => item.fail), itemStyle: { color: '#ef4444' } },
        { name: '错误', type: 'bar', barWidth: 22, stack: 'total', data: setDistribution.value.map(item => item.error), itemStyle: { color: '#f59e0b' } },
        { name: '未执行', type: 'bar', barWidth: 22, stack: 'total', data: setDistribution.value.map(item => item.pending), itemStyle: { color: '#64748b' } }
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
    monitorDetail.value = {}
    Object.assign(taskConfig, { envId: '', agentIds: '', singleExecNumber: null, errorRetryCount: null, timeOut: null, createBy: '', createTime: null })
    await nextTick()
    renderCharts()
    return
  }
  const [eff, dist, agentRes, setDist, alarmRes, _, logRes, configRes, execDetailRes] = await Promise.all([
    getMonitorEfficiency(rid),
    getMonitorResultDistribution(rid),
    getMonitorAgentResources({ recordId: rid, ...(taskId.value ? { taskId: taskId.value } : {}) }),
    getMonitorSetDistribution(rid),
    getMonitorAlarms(rid),
    loadCaseResults(),
    getMonitorLogs(rid),
    getExecutionConfig(rid),
    getExecutionDetail(rid)
  ])
  Object.assign(taskConfig, configRes.data || {})
  monitorDetail.value = execDetailRes.data || {}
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
.monitor-page {
  width: 100%;
  height: 100vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  padding: 14px 16px 18px;
  color: #dbe5f5;
  background:
    radial-gradient(circle at 18% 30%, rgba(37, 99, 235, 0.16), transparent 36%),
    radial-gradient(circle at 82% 20%, rgba(88, 28, 135, 0.24), transparent 40%),
    linear-gradient(135deg, #091225 0%, #0b1428 45%, #11162e 100%);
}
.monitor-header { flex-shrink: 0; display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.monitor-title-wrap { display: flex; align-items: center; gap: 8px; min-width: 0; }
.monitor-title-icon { width: 22px; height: 22px; border-radius: 4px; display: inline-flex; align-items: center; justify-content: center; color: #60a5fa; background: rgba(59, 130, 246, 0.16); font-size: 14px; }
.monitor-title { font-size: 17px; font-weight: 700; color: #f8fafc; white-space: nowrap; }
.header-divider { color: #334155; }
.monitor-subtitle { color: #a8b6cc; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.monitor-status { display: flex; align-items: center; gap: 14px; flex-shrink: 0; }
.status-pill { display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 14px; font-size: 12px; border: 1px solid rgba(148, 163, 184, 0.3); background: rgba(30, 41, 59, 0.7); color: #cbd5e1; }
.status-pill .status-dot { width: 6px; height: 6px; border-radius: 50%; background: #94a3b8; box-shadow: 0 0 8px currentColor; }
.status-pill.status-2 { color: #93c5fd; border-color: rgba(59, 130, 246, 0.45); background: rgba(30, 64, 175, 0.25); }
.status-pill.status-2 .status-dot { background: #60a5fa; }
.status-pill.status-3 { color: #fbbf24; border-color: rgba(245, 158, 11, 0.45); background: rgba(146, 64, 14, 0.22); }
.status-pill.status-3 .status-dot { background: #fbbf24; }
.status-pill.status-4 { color: #c4b5fd; }
.monitor-clock { color: #cbd5e1; font-variant-numeric: tabular-nums; font-size: 13px; }

.metric-grid { flex-shrink: 0; display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 10px; margin-bottom: 12px; }
.metric-card { display: flex; align-items: center; gap: 10px; min-height: 64px; padding: 10px 12px; border: 1px solid rgba(71, 85, 105, 0.42); border-radius: 6px; background: linear-gradient(145deg, rgba(30, 41, 59, 0.88), rgba(15, 23, 42, 0.92)); box-shadow: inset 0 1px 0 rgba(148, 163, 184, 0.08), 0 6px 18px rgba(2, 6, 23, 0.22); }
.metric-icon { width: 34px; height: 34px; border-radius: 6px; display: inline-flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }
.accent-blue .metric-icon { color: #60a5fa; background: rgba(59, 130, 246, 0.18); }
.accent-purple .metric-icon { color: #a78bfa; background: rgba(124, 58, 237, 0.2); }
.accent-orange .metric-icon { color: #fbbf24; background: rgba(245, 158, 11, 0.18); }
.accent-green .metric-icon { color: #34d399; background: rgba(16, 185, 129, 0.18); }
.metric-content { min-width: 0; }
.metric-label { color: #94a3b8; font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.metric-value { margin-top: 5px; font-size: 18px; font-weight: 700; color: #f8fafc; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.no-record-tip { margin: 8px 0 12px; padding: 8px 12px; border: 1px dashed #334155; border-radius: 6px; color: #94a3b8; }
.monitor-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 1.18fr 0.95fr 1.08fr;
  grid-template-rows: minmax(0, 1.25fr) minmax(0, 0.95fr) minmax(0, 0.9fr);
  gap: 12px;
}
.panel { position: relative; min-width: 0; padding: 12px 14px; border: 1px solid rgba(71, 85, 105, 0.4); border-radius: 6px; background: linear-gradient(150deg, rgba(20, 32, 56, 0.9), rgba(12, 20, 38, 0.94)); box-shadow: inset 0 1px 0 rgba(148, 163, 184, 0.06); overflow: hidden; }
.panel-efficiency { grid-column: 1; grid-row: 1; }
.panel-result { grid-column: 2; grid-row: 1; }
.panel-agents { grid-column: 3; grid-row: 1; }
.panel-set { grid-column: 1; grid-row: 2; }
.panel-taskinfo { grid-column: 2; grid-row: 2 / span 2; }
.panel-alarm { grid-column: 3; grid-row: 2; }
.panel-case { grid-column: 1; grid-row: 3; }
.panel-log { grid-column: 3; grid-row: 3; }
.panel-title { margin-bottom: 8px; font-size: 13px; font-weight: 600; color: #e2e8f0; }
.chart-box { width: 100%; height: calc(100% - 26px); min-height: 0; }
.chart-large { height: calc(100% - 26px); min-height: 0; }
.panel-empty { position: absolute; inset: 54px 0 0; display: flex; align-items: center; justify-content: center; color: #64748b; font-size: 13px; pointer-events: none; }

.donut-wrap { position: relative; width: 100%; height: calc(100% - 26px); }
.donut-center { position: absolute; left: 32%; top: 56%; transform: translate(-50%, -50%); display: flex; flex-direction: column; align-items: center; gap: 2px; pointer-events: none; }
.donut-center strong { font-size: 20px; line-height: 1.2; color: #f8fafc; }
.donut-center span { font-size: 11px; color: #94a3b8; }
.donut-total { position: absolute; left: 32%; bottom: 4%; transform: translateX(-50%); font-size: 11px; color: #94a3b8; white-space: nowrap; pointer-events: none; }

.agent-list { display: grid; gap: 10px; max-height: calc(100% - 26px); overflow-y: auto; overflow-x: hidden; scrollbar-width: none; }
.agent-item { padding: 10px 12px; border: 1px solid rgba(71, 85, 105, 0.45); border-radius: 5px; background: rgba(15, 23, 42, 0.56); }
.agent-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; font-weight: 600; color: #e2e8f0; font-size: 13px; }
.agent-name { display: inline-flex; align-items: center; gap: 6px; }
.status-dot.online { width: 6px; height: 6px; border-radius: 50%; background: #4f8cff; display: inline-block; }
.agent-ratio { color: #cbd5e1; font-size: 12px; font-weight: 500; }
.agent-row { display: flex; justify-content: space-between; margin: 7px 0 4px; color: #94a3b8; font-size: 11px; }

.task-info-panel { height: calc(100% - 26px); overflow-y: auto; overflow-x: hidden; padding-right: 4px; scrollbar-width: none; }
.task-info-panel::-webkit-scrollbar { display: none; }
.info-section-title { margin: 0 0 8px; padding-left: 8px; border-left: 2px solid #3b82f6; color: #bfdbfe; font-size: 12px; font-weight: 600; }
.info-section-title:not(:first-child) { margin-top: 14px; }
.info-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 12px; }
.info-item { display: flex; align-items: flex-start; gap: 8px; padding: 7px 9px; border: 1px solid rgba(71, 85, 105, 0.32); border-radius: 4px; background: rgba(15, 23, 42, 0.42); min-width: 0; }
.info-item.full { grid-column: 1 / -1; }
.info-label { flex: 0 0 88px; color: #94a3b8; font-size: 11px; line-height: 1.5; }
.info-value { flex: 1; min-width: 0; color: #e2e8f0; font-size: 12px; line-height: 1.5; word-break: break-all; }
.info-value.mono { font-family: Consolas, Monaco, monospace; font-size: 11px; }
.status-pill.inline { padding: 1px 8px; font-size: 11px; vertical-align: middle; }
.sub-tabs { display: flex; align-items: center; gap: 4px; margin-bottom: 6px; flex-wrap: wrap; }
.sub-tab { padding: 3px 10px; border-radius: 3px; font-size: 11px; color: #94a3b8; cursor: pointer; user-select: none; }
.sub-tab:hover { color: #cbd5e1; }
.sub-tab.active { color: #fff; background: #2563eb; }
.panel-case .sub-tabs, .panel-log .sub-tabs { padding-bottom: 7px; border-bottom: 1px solid rgba(71, 85, 105, 0.35); }

.alarm-list, .log-list, .case-list { max-height: calc(100% - 66px); overflow-y: auto; overflow-x: hidden; display: grid; gap: 6px; scrollbar-width: none; }
.alarm-list::-webkit-scrollbar, .log-list::-webkit-scrollbar, .case-list::-webkit-scrollbar, .agent-list::-webkit-scrollbar { display: none; }
.alarm-item { padding: 8px; border: 1px solid rgba(185, 28, 28, 0.55); border-radius: 5px; background: rgba(127, 29, 29, 0.18); }
.alarm-info { color: #fecaca; font-size: 12px; }
.alarm-time { margin-top: 4px; color: #94a3b8; font-size: 11px; }
.case-item { display: flex; align-items: center; gap: 7px; padding: 6px 4px; border-bottom: 1px solid rgba(71, 85, 105, 0.24); cursor: pointer; min-width: 0; }
.case-item:hover { background: rgba(59, 130, 246, 0.08); }
.case-icon { width: 16px; height: 16px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 10px; color: #052e16; background: #22c55e; flex-shrink: 0; }
.case-icon.status-2 { background: #ef4444; color: #fff; }
.case-icon.status-3 { background: #f59e0b; color: #fff; }
.case-icon.status-4 { background: #64748b; color: #fff; }
.case-time { color: #94a3b8; font-size: 11px; flex-shrink: 0; }
.case-agent-tag { color: #60a5fa; font-size: 11px; flex-shrink: 0; }
.case-name { color: #dbe5f5; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.log-item { display: flex; gap: 8px; padding: 3px 0; border-bottom: 1px dashed rgba(71, 85, 105, 0.25); font-size: 11px; }
.log-time { color: #64748b; flex-shrink: 0; }
.log-message { color: #cbd5e1; white-space: pre-wrap; word-break: break-all; }
.detail-log-title { margin: 14px 0 6px; font-weight: 600; }
.detail-log { max-height: 280px; overflow: auto; margin: 0; padding: 10px; background: #f5f7fa; border-radius: 4px; font-size: 12px; white-space: pre-wrap; }
.monitor-page :deep(.el-empty__description p) { color: #64748b; }
.monitor-page :deep(.el-pagination) { --el-pagination-bg-color: #0f172a; --el-pagination-text-color: #cbd5e1; --el-pagination-button-bg-color: #0f172a; margin-top: 6px; }
.monitor-page :deep(.el-progress-bar__outer) { background-color: rgba(148, 163, 184, 0.16); }
</style>
