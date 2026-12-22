<template>
  <div class="app-container history-page">
    <div class="page-header">
      <div class="page-heading">
        <span class="heading-bar" />
        <span class="page-title">历史统计</span>
      </div>
      <el-button @click="goBack">返回</el-button>
    </div>

    <el-form :inline="true" :model="query" class="query-form">
      <el-form-item label="被测环境">
        <el-select v-model="query.envId" clearable filterable allow-create placeholder="请选择被测环境" style="width: 180px">
          <el-option v-for="item in envOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="执行时间">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          value-format="YYYY-MM-DD"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          style="width: 260px"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="toolbar">
      <el-button type="danger" plain icon="Delete" v-hasPermi="['autotest:task:remove']" :disabled="!selectedIds.length" @click="handleBatchDelete">批量删除</el-button>
      <span v-if="selectedIds.length" class="selected-tip">已选 {{ selectedIds.length }} 条</span>
      <el-button class="refresh-btn" link icon="Refresh" title="刷新" @click="load" />
    </div>

    <el-table ref="tableRef" v-loading="loading" :data="rows" border @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="50" align="center" />
      <el-table-column prop="taskName" label="名称" min-width="200" show-overflow-tooltip />
      <el-table-column label="开始时间" width="165" align="center">
        <template #default="{ row }">{{ formatTime(row.startTime) }}</template>
      </el-table-column>
      <el-table-column label="结束时间" width="165" align="center">
        <template #default="{ row }">{{ formatTime(row.endTime) }}</template>
      </el-table-column>
      <el-table-column label="被测环境" width="110" align="center">
        <template #default="{ row }">{{ envLabel(row.envId) }}</template>
      </el-table-column>
      <el-table-column prop="agentCount" label="执行机数量" width="100" align="center" />
      <el-table-column label="执行耗时" width="135" align="center">
        <template #default="{ row }">{{ formatDuration(row.costTime) }}</template>
      </el-table-column>
      <el-table-column label="执行状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="statusMeta(row.taskStatus).type">{{ statusMeta(row.taskStatus).label }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="setCount" label="执行集数量" width="100" align="center" />
      <el-table-column prop="caseCount" label="用例数量" width="90" align="center" />
      <el-table-column prop="successCount" label="成功" width="75" align="center" />
      <el-table-column prop="failCount" label="失败" width="75" align="center" />
      <el-table-column prop="errorCount" label="错误" width="75" align="center" />
      <el-table-column label="操作" width="130" fixed="right" align="center">
        <template #default="{ row }">
          <el-button link type="danger" v-hasPermi="['autotest:task:remove']" @click="handleDelete(row)">删除</el-button>
          <el-button link type="primary" @click="openDetail(row)">详情</el-button>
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
  </div>
</template>

<script setup name="AutoTestTaskHistory">
import { nextTick, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { deleteHistoryRecords, listHistoryStats } from '@/api/autotest/task'

const { proxy } = getCurrentInstance()
const router = useRouter()
const tableRef = ref()
const loading = ref(false)
const rows = ref([])
const total = ref(0)
const selectedIds = ref([])
const dateRange = ref([])
const query = reactive({ pageNum: 1, pageSize: 15, envId: undefined, startTime: undefined, endTime: undefined })
const envOptions = [
  { label: '测试环境', value: 'test' },
  { label: '预发环境', value: 'pre' },
  { label: '生产环境', value: 'prod' }
]

function goBack() {
  router.push('/project-implementation/automation-test/task')
}

function statusMeta(status) {
  const map = {
    1: { label: '待执行', type: 'info' },
    2: { label: '执行中', type: 'success' },
    3: { label: '已完成', type: 'primary' },
    4: { label: '已暂停', type: 'warning' }
  }
  return map[status] || { label: '未知', type: 'info' }
}

function envLabel(envId) {
  return envOptions.find(item => item.value === envId)?.label || envId || '-'
}

function formatTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 19)
}

function formatDuration(seconds) {
  const totalSeconds = Math.max(0, Number(seconds) || 0)
  const h = String(Math.floor(totalSeconds / 3600)).padStart(2, '0')
  const m = String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, '0')
  const s = String(totalSeconds % 60).padStart(2, '0')
  return `${h}时${m}分${s}秒`
}

function load() {
  loading.value = true
  query.startTime = dateRange.value?.[0]
  query.endTime = dateRange.value?.[1]
  listHistoryStats(query)
    .then(res => {
      rows.value = res.rows || []
      total.value = res.total || 0
      selectedIds.value = []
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
  query.envId = undefined
  dateRange.value = []
  query.pageNum = 1
  load()
}

function handleSelectionChange(selection) {
  selectedIds.value = selection.map(item => item.recordId)
}

function handleDelete(row) {
  proxy.$modal.confirm('确认删除该执行历史吗？关联执行结果将一并软删除。').then(() => deleteHistoryRecords([row.recordId])).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    load()
  })
}

function handleBatchDelete() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认删除选中的 ${selectedIds.value.length} 条执行历史吗？`).then(() => deleteHistoryRecords(selectedIds.value)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    load()
  })
}

function openDetail(row) {
  router.push({ path: '/autotest/task/execution-detail', query: { recordId: row.recordId } })
}

load()
</script>

<style scoped>
.history-page { padding: 16px; }
.page-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.page-heading { display: flex; align-items: center; gap: 8px; }
.heading-bar { width: 3px; height: 16px; border-radius: 2px; background: var(--el-color-primary); }
.page-title { font-size: 15px; font-weight: 600; }
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.selected-tip { color: var(--el-text-color-secondary); font-size: 13px; }
.refresh-btn { margin-left: auto; }
</style>
