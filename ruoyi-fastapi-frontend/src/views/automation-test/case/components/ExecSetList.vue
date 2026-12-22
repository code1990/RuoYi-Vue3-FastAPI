<template>
  <div class="execset-manage">
    <template v-if="viewMode === 'list'">
      <el-form :inline="true" :model="query" class="query-form">
        <el-form-item label="执行集名称">
          <el-input v-model="query.name" clearable placeholder="请输入执行集名称" @keyup.enter="handleQuery" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
          <el-button icon="Refresh" @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
      <div class="toolbar">
        <el-button type="primary" icon="Plus" v-hasPermi="['autotest:case:add']" @click="openAdd">新增执行集</el-button>
        <el-button type="success" plain v-hasPermi="['autotest:case:execute']" :disabled="!selectedIds.length" @click="handleRunSelected">立即执行</el-button>
        <el-button icon="Clock" @click="openRunHistory">执行历史</el-button>
        <el-button type="danger" plain icon="Delete" v-hasPermi="['autotest:case:remove']" :disabled="!selectedIds.length" @click="handleBatchDelete">删除</el-button>
        <span v-if="selectedIds.length" class="selected-tip">已选 {{ selectedIds.length }} 项</span>
        <el-button class="refresh-btn" link icon="Refresh" title="刷新" @click="load" />
      </div>
      <el-table ref="tableRef" v-loading="loading" :data="rows" border @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="50" align="center" />
        <el-table-column type="index" label="序号" width="65" align="center" :index="indexMethod" />
        <el-table-column prop="setName" label="执行集名称" min-width="220" show-overflow-tooltip />
        <el-table-column prop="setDesc" label="执行集描述" min-width="220" show-overflow-tooltip />
        <el-table-column prop="setLevel" label="执行级别" width="90" align="center" />
        <el-table-column prop="caseCount" label="用例数量" width="90" align="center" />
        <el-table-column prop="createBy" label="创建人" width="100" />
        <el-table-column label="创建时间" width="165" align="center"><template #default="{ row }">{{ formatTime(row.createTime) }}</template></el-table-column>
        <el-table-column prop="updateBy" label="更新人" width="100" />
        <el-table-column label="更新时间" width="165" align="center"><template #default="{ row }">{{ formatTime(row.updateTime) }}</template></el-table-column>
        <el-table-column label="操作" width="140" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" v-hasPermi="['autotest:case:edit']" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" v-hasPermi="['autotest:case:remove']" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <pagination v-show="total > 0" v-model:page="query.pageNum" v-model:limit="query.pageSize" :total="total" :page-sizes="[10, 15, 20, 50]" @pagination="load" />
    </template>

    <template v-else>
      <div class="edit-header">
        <el-button link type="primary" icon="ArrowLeft" @click="viewMode = 'list'">返回执行集列表</el-button>
        <span class="edit-title">{{ form.setId ? '编辑执行集' : '新增执行集' }}</span>
      </div>
      <el-card shadow="never" class="edit-card">
        <div class="section-title">基本信息</div>
        <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="执行集名称" prop="setName">
                <el-input v-model="form.setName" maxlength="500" placeholder="请输入执行集名称" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="执行级别">
                <el-select v-model="form.setLevel" clearable style="width: 100%">
                  <el-option v-for="item in levelOptions" :key="item" :label="item" :value="item" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="24">
              <el-form-item label="执行集描述">
                <el-input v-model="form.setDesc" type="textarea" :rows="2" placeholder="请输入执行集描述" />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>
      </el-card>
      <el-card shadow="never" class="edit-card">
        <div class="cases-header">
          <span class="section-title">已选用例</span>
          <div class="cases-toolbar">
            <el-input v-model="caseKeyword" clearable placeholder="搜索已选用例" style="width: 220px" />
            <el-button type="primary" icon="Plus" @click="openCaseDialog">添加用例</el-button>
            <el-button type="danger" plain :disabled="!selectedCaseRows.length" @click="batchRemoveCases">批量移除</el-button>
          </div>
        </div>
        <el-table :data="filteredCases" border size="small" @selection-change="rows => (selectedCaseRows = rows)">
          <el-table-column type="selection" width="45" align="center" />
          <el-table-column type="index" label="序号" width="60" align="center" />
          <el-table-column prop="tcName" label="用例名称" min-width="220" show-overflow-tooltip />
          <el-table-column prop="tcDesc" label="描述" min-width="180" show-overflow-tooltip />
          <el-table-column label="类型" width="80" align="center"><template #default="{ row }">{{ optionLabel(caseTypeOptions, row.tcType) }}</template></el-table-column>
          <el-table-column prop="stepCount" label="步骤数量" width="90" align="center" />
          <el-table-column label="操作" width="160" align="center">
            <template #default="{ row }">
              <el-button link type="primary" size="small" icon="Top" :disabled="filteredCases.indexOf(row) === 0" @click="moveCase(row, -1)" />
              <el-button link type="primary" size="small" icon="Bottom" :disabled="filteredCases.indexOf(row) === filteredCases.length - 1" @click="moveCase(row, 1)" />
              <el-button link type="danger" size="small" @click="removeCase(row)">移除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
      <div class="action-bar">
        <el-button @click="viewMode = 'list'">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveTestSet">保存</el-button>
      </div>
    </template>

    <el-dialog v-model="caseDialogVisible" title="选择用例" width="1100px" top="6vh" destroy-on-close>
      <div class="dialog-split">
        <aside class="dialog-tree">
          <el-input v-model="dialogTreeKeyword" size="small" clearable placeholder="搜索目录名称" class="tree-search" />
          <el-tree
            ref="dialogTreeRef"
            :data="dialogTreeData"
            node-key="id"
            default-expand-all
            highlight-current
            :expand-on-click-node="false"
            :filter-node-method="filterNode"
            @node-click="handleDialogNodeClick"
          >
            <template #default="{ data }"><span>{{ data.name }}</span></template>
          </el-tree>
        </aside>
        <section class="dialog-content">
          <el-form :inline="true" :model="dialogQuery" class="query-form">
            <el-form-item label="用例名称">
              <el-input v-model="dialogQuery.name" clearable placeholder="请输入用例名称" @keyup.enter="dialogSearch" />
            </el-form-item>
            <el-form-item label="类型">
              <el-select v-model="dialogQuery.tcType" clearable placeholder="全部" style="width: 110px">
                <el-option v-for="item in caseTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="dialogSearch">查询</el-button>
              <el-button @click="dialogReset">重置</el-button>
            </el-form-item>
          </el-form>
          <el-table v-loading="dialogLoading" :data="dialogRows" border size="small">
            <el-table-column width="50" align="center">
              <template #default="{ row }">
                <el-checkbox :model-value="selectedCaseIds.includes(row.tcSid)" @change="value => toggleCaseSelection(row, value)" />
              </template>
            </el-table-column>
            <el-table-column type="index" label="序号" width="60" align="center" :index="dialogIndexMethod" />
            <el-table-column prop="tcName" label="用例名称" min-width="200" show-overflow-tooltip />
            <el-table-column prop="tcDesc" label="描述" min-width="150" show-overflow-tooltip />
            <el-table-column label="类型" width="75" align="center"><template #default="{ row }">{{ optionLabel(caseTypeOptions, row.tcType) }}</template></el-table-column>
            <el-table-column prop="stepCount" label="步骤" width="65" align="center" />
          </el-table>
          <pagination
            v-show="dialogTotal > 0"
            v-model:page="dialogQuery.pageNum"
            v-model:limit="dialogQuery.pageSize"
            :total="dialogTotal"
            @pagination="loadDialogCases"
          />
        </section>
      </div>
      <template #footer>
        <span class="dialog-selected-tip">已选 {{ selectedCaseIds.length }} 个用例</span>
        <el-button @click="caseDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCaseSelection">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="historyVisible" title="执行历史" width="960px">
      <el-table v-loading="historyLoading" :data="historyRows" border size="small">
        <el-table-column prop="testrunno" label="执行编号" width="180" />
        <el-table-column prop="name" label="名称" min-width="200" show-overflow-tooltip />
        <el-table-column label="状态" width="90" align="center"><template #default="{ row }">{{ runStatusLabel(row.status) }}</template></el-table-column>
        <el-table-column prop="testcasenum" label="用例数" width="80" align="center" />
        <el-table-column prop="envId" label="环境" width="100" align="center" />
        <el-table-column label="开始时间" width="160"><template #default="{ row }">{{ formatTime(row.starttime) }}</template></el-table-column>
        <el-table-column label="结束时间" width="160"><template #default="{ row }">{{ formatTime(row.endtime) }}</template></el-table-column>
        <el-table-column label="耗时" width="130"><template #default="{ row }">{{ formatDuration(row.costTime) }}</template></el-table-column>
      </el-table>
      <pagination v-show="historyTotal > 0" v-model:page="historyQuery.pageNum" v-model:limit="historyQuery.pageSize" :total="historyTotal" @pagination="loadRunHistory" />
      <template #footer><el-button type="primary" @click="historyVisible = false">关闭</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestExecSetList">
import { computed, nextTick, reactive, ref, watch } from 'vue'
import {
  addTestSet,
  delTestSets,
  getTestSet,
  listCaseTree,
  listCases,
  listRunHistory,
  listTestSets,
  runCaseOrSet,
  updateTestSet
} from '@/api/autotest/case'

const { proxy } = getCurrentInstance()
const levelOptions = ['P0', 'P1', 'P2', 'P3']
const caseTypeOptions = [
  { label: '接口', value: 1 },
  { label: 'UI', value: 2 },
  { label: '功能', value: 3 }
]

function optionLabel(options, value) {
  return options.find(item => item.value === value)?.label || value || '-'
}
function formatTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 19)
}
function formatDuration(seconds) {
  const total = Math.max(0, Number(seconds) || 0)
  return `${String(Math.floor(total / 3600)).padStart(2, '0')}时${String(Math.floor((total % 3600) / 60)).padStart(2, '0')}分${String(total % 60).padStart(2, '0')}秒`
}
function runStatusLabel(status) {
  return { 1: '待执行', 2: '执行中', 3: '已完成', 4: '已停止' }[status] || '未知'
}

const tableRef = ref()
const formRef = ref()
const viewMode = ref('list')
const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const total = ref(0)
const selectedIds = ref([])
const selectedRows = ref([])
const query = reactive({ pageNum: 1, pageSize: 15, name: undefined })

const form = reactive({ setId: undefined, setName: '', setDesc: '', setLevel: 'P1', projectId: '517', cases: [] })
const rules = { setName: [{ required: true, message: '执行集名称不能为空', trigger: 'blur' }] }
const caseKeyword = ref('')
const selectedCaseRows = ref([])
const filteredCases = computed(() => {
  const keyword = (caseKeyword.value || '').toLowerCase()
  const list = form.cases || []
  return keyword ? list.filter(item => (item.tcName || '').toLowerCase().includes(keyword)) : list
})

const caseDialogVisible = ref(false)
const dialogTreeRef = ref()
const dialogTreeData = ref([])
const dialogTreeKeyword = ref('')
const dialogRows = ref([])
const dialogTotal = ref(0)
const dialogLoading = ref(false)
const dialogQuery = reactive({ pageNum: 1, pageSize: 10, name: undefined, tcType: undefined, treeNodeId: undefined })
const selectedCaseIds = ref([])
const caseCache = reactive({})

const historyVisible = ref(false)
const historyLoading = ref(false)
const historyRows = ref([])
const historyTotal = ref(0)
const historyQuery = reactive({ pageNum: 1, pageSize: 15 })

function filterNode(value, data) {
  return !value || (data.name || '').toLowerCase().includes(value.toLowerCase())
}
watch(dialogTreeKeyword, value => dialogTreeRef.value?.filter(value))

function indexMethod(index) {
  return (query.pageNum - 1) * query.pageSize + index + 1
}
function dialogIndexMethod(index) {
  return (dialogQuery.pageNum - 1) * dialogQuery.pageSize + index + 1
}

function load() {
  loading.value = true
  listTestSets(query)
    .then(res => {
      rows.value = res.rows || []
      total.value = res.total || 0
      selectedIds.value = []
      selectedRows.value = []
      nextTick(() => tableRef.value?.clearSelection())
    })
    .finally(() => { loading.value = false })
}
function handleQuery() { query.pageNum = 1; load() }
function resetQuery() { query.name = undefined; query.pageNum = 1; load() }
function handleSelectionChange(selection) {
  selectedRows.value = selection
  selectedIds.value = selection.map(item => item.setId)
}

function resetForm() {
  Object.assign(form, { setId: undefined, setName: '', setDesc: '', setLevel: 'P1', projectId: '517', cases: [] })
  caseKeyword.value = ''
  selectedCaseRows.value = []
}
function openAdd() {
  resetForm()
  viewMode.value = 'edit'
  nextTick(() => formRef.value?.clearValidate())
}
function openEdit(row) {
  getTestSet(row.setId).then(res => {
    const detail = res.data || {}
    resetForm()
    Object.assign(form, {
      setId: detail.setId,
      setName: detail.setName || '',
      setDesc: detail.setDesc || '',
      setLevel: detail.setLevel || 'P1',
      projectId: detail.projectId || '517',
      cases: (detail.cases || []).map(item => ({ ...item }))
    })
    viewMode.value = 'edit'
    nextTick(() => formRef.value?.clearValidate())
  })
}
function saveTestSet() {
  formRef.value.validate(valid => {
    if (!valid) return
    saving.value = true
    const payload = {
      setId: form.setId,
      setName: form.setName,
      setDesc: form.setDesc,
      setLevel: form.setLevel,
      projectId: form.projectId,
      caseIds: (form.cases || []).map(item => item.tcSid)
    }
    const request = form.setId ? updateTestSet : addTestSet
    request(payload)
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        viewMode.value = 'list'
        load()
      })
      .finally(() => { saving.value = false })
  })
}
function moveCase(row, offset) {
  const visible = filteredCases.value
  const currentVisibleIndex = visible.indexOf(row)
  const targetVisible = visible[currentVisibleIndex + offset]
  if (!targetVisible) return
  const list = form.cases
  const currentIndex = list.indexOf(row)
  const targetIndex = list.indexOf(targetVisible)
  list.splice(currentIndex, 1)
  list.splice(targetIndex, 0, row)
}
function removeCase(row) {
  const index = form.cases.indexOf(row)
  if (index >= 0) form.cases.splice(index, 1)
}
function batchRemoveCases() {
  const ids = new Set(selectedCaseRows.value.map(item => item.tcSid))
  form.cases = form.cases.filter(item => !ids.has(item.tcSid))
  selectedCaseRows.value = []
}

function openCaseDialog() {
  Object.keys(caseCache).forEach(key => delete caseCache[key])
  selectedCaseIds.value = (form.cases || []).map(item => item.tcSid)
  ;(form.cases || []).forEach(item => { caseCache[item.tcSid] = { ...item } })
  Object.assign(dialogQuery, { pageNum: 1, pageSize: 10, name: '', tcType: undefined, treeNodeId: undefined })
  dialogTreeKeyword.value = ''
  caseDialogVisible.value = true
  listCaseTree().then(res => { dialogTreeData.value = res.data || [] })
  loadDialogCases()
}
function handleDialogNodeClick(data) {
  dialogQuery.treeNodeId = data.id
  dialogQuery.pageNum = 1
  loadDialogCases()
}
function loadDialogCases() {
  dialogLoading.value = true
  listCases(dialogQuery)
    .then(res => {
      dialogRows.value = res.rows || []
      dialogTotal.value = res.total || 0
      dialogRows.value.forEach(row => { caseCache[row.tcSid] = { ...row } })
    })
    .finally(() => { dialogLoading.value = false })
}
function dialogSearch() { dialogQuery.pageNum = 1; loadDialogCases() }
function dialogReset() {
  dialogQuery.name = undefined
  dialogQuery.tcType = undefined
  dialogQuery.treeNodeId = undefined
  dialogQuery.pageNum = 1
  loadDialogCases()
}
function toggleCaseSelection(row, checked) {
  caseCache[row.tcSid] = { ...row }
  if (checked) {
    if (!selectedCaseIds.value.includes(row.tcSid)) selectedCaseIds.value.push(row.tcSid)
  } else {
    selectedCaseIds.value = selectedCaseIds.value.filter(item => item !== row.tcSid)
  }
}
function confirmCaseSelection() {
  form.cases = selectedCaseIds.value
    .map(id => caseCache[id])
    .filter(Boolean)
    .map(item => ({ ...item }))
  caseDialogVisible.value = false
}

function handleDelete(row) {
  proxy.$modal.confirm(`确认删除执行集“${row.setName}”吗？`).then(() => delTestSets(row.setId)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    load()
  })
}
function handleBatchDelete() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认删除选中的 ${selectedIds.value.length} 个执行集吗？`).then(() => delTestSets(selectedIds.value.join(','))).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    load()
  })
}
function handleRunSelected() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认立即执行选中的 ${selectedIds.value.length} 个执行集吗？`).then(async () => {
    for (const setId of selectedIds.value) {
      await runCaseOrSet({ targetType: 'set', targetId: setId, envId: 'test', agentIds: '56', projectId: '517' })
    }
    proxy.$modal.msgSuccess('执行任务已创建')
    openRunHistory()
  })
}
function openRunHistory() {
  historyVisible.value = true
  historyQuery.pageNum = 1
  loadRunHistory()
}
function loadRunHistory() {
  historyLoading.value = true
  listRunHistory(historyQuery)
    .then(res => {
      historyRows.value = res.rows || []
      historyTotal.value = res.total || 0
    })
    .finally(() => { historyLoading.value = false })
}

load()
</script>

<style scoped>
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
.selected-tip { color: var(--el-text-color-secondary); font-size: 13px; }
.refresh-btn { margin-left: auto; }
.edit-header { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.edit-title { font-size: 16px; font-weight: 600; }
.edit-card { margin-bottom: 12px; }
.section-title { font-size: 15px; font-weight: 600; margin-bottom: 14px; }
.cases-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 10px; }
.cases-header .section-title { margin-bottom: 0; }
.cases-toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.action-bar { position: sticky; bottom: 0; display: flex; justify-content: flex-end; gap: 10px; padding: 12px 16px; background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 4px; }
.dialog-split { display: flex; gap: 14px; height: 520px; }
.dialog-tree { width: 230px; flex-shrink: 0; border: 1px solid var(--el-border-color-lighter); border-radius: 4px; padding: 10px; overflow: auto; }
.dialog-tree .tree-search { margin-bottom: 8px; }
.dialog-content { flex: 1; min-width: 0; overflow: auto; }
.dialog-selected-tip { float: left; color: var(--el-text-color-secondary); font-size: 13px; line-height: 32px; }
</style>
