<template>
  <div class="app-container project-page">
    <el-form :inline="true" :model="query" class="query-form">
      <el-form-item label="关键字">
        <el-input v-model="query.keyword" clearable placeholder="请输入项目名称、编号或简介" style="width: 280px" @keyup.enter="handleQuery" />
      </el-form-item>
      <el-form-item label="项目阶段">
        <el-select v-model="query.status" clearable placeholder="请选择项目阶段" style="width: 150px">
          <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="项目类型">
        <el-select v-model="query.type" clearable placeholder="请选择项目类型" style="width: 160px">
          <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
        <el-button icon="Refresh" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="toolbar">
      <el-button type="primary" icon="Plus" v-hasPermi="['autotest:project:add']" @click="openAdd">新增项目</el-button>
      <el-button @click="proxy.$modal.msg('项目角色管理功能待接入')">项目角色管理</el-button>
      <el-button class="refresh-btn" link icon="Refresh" title="刷新" @click="load" />
    </div>

    <el-table ref="tableRef" v-loading="loading" :data="rows" border>
      <el-table-column type="selection" width="50" align="center" />
      <el-table-column type="index" label="序号" width="65" align="center" :index="indexMethod" />
      <el-table-column prop="pName" label="项目名称" min-width="180" show-overflow-tooltip />
      <el-table-column prop="pSno" label="项目编号" width="160" show-overflow-tooltip />
      <el-table-column prop="pDesc" label="项目简介" min-width="220" show-overflow-tooltip />
      <el-table-column prop="managerNames" label="项目经理" min-width="140" show-overflow-tooltip />
      <el-table-column label="项目类型" width="130" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="tagType(typeOptions, row.pType)">{{ dictLabel(typeOptions, row.pType) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="项目阶段" width="110" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="tagType(statusOptions, row.pStatus)">{{ dictLabel(statusOptions, row.pStatus) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="项目时间" width="230" align="center">
        <template #default="{ row }">{{ formatRange(row) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right" align="center">
        <template #default="{ row }">
          <el-button link type="primary" v-hasPermi="['autotest:project:edit']" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" v-hasPermi="['autotest:project:remove']" @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="dialogVisible" :title="form.pSid ? '编辑项目' : '新增项目'" width="760px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="关联项管项目">
              <el-select
                v-model="selectedDevSno"
                filterable
                remote
                clearable
                :remote-method="searchDevProjects"
                :loading="devLoading"
                placeholder="输入关键字搜索研发项目"
                style="width: 100%"
                @change="handleDevChange"
              >
                <el-option v-for="item in devProjectOptions" :key="item.devSno" :label="`${item.devName}（${item.devSno}）`" :value="item.devSno" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目名称" prop="pName">
              <el-input v-model="form.pName" maxlength="200" placeholder="请输入项目名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目类型" prop="pType">
              <el-select v-model="form.pType" placeholder="请选择项目类型" style="width: 100%">
                <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号">
              <el-input v-model="form.pSno" maxlength="100" placeholder="留空自动生成" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目阶段" prop="pStatus">
              <el-select v-model="form.pStatus" placeholder="请选择项目阶段" style="width: 100%">
                <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目经理" prop="managerIds">
              <el-select v-model="form.managerIds" multiple filterable placeholder="请选择项目经理" style="width: 100%">
                <el-option v-for="item in userOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="项目时间">
              <el-date-picker
                v-model="dateRange"
                type="daterange"
                value-format="YYYY-MM-DD"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="项目简介">
              <el-input v-model="form.pDesc" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="请输入项目简介" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveProject">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestProject">
import { computed, nextTick, reactive, ref } from 'vue'
import {
  addProject,
  delProjects,
  getProject,
  listDevProjects,
  listProjectUsers,
  listProjects,
  updateProject
} from '@/api/autotest/project'

const { proxy } = getCurrentInstance()
const { autotest_project_type, autotest_project_status } = proxy.useDict('autotest_project_type', 'autotest_project_status')

const fallbackTypeOptions = [
  { label: '研发项目', value: '1', elTagType: 'primary' },
  { label: '每日冒烟测试', value: '2', elTagType: 'success' },
  { label: '常规测试', value: '3', elTagType: 'info' }
]
const fallbackStatusOptions = [
  { label: '待启动', value: '1', elTagType: 'info' },
  { label: '进行中', value: '2', elTagType: 'success' },
  { label: '已完成', value: '3', elTagType: 'primary' },
  { label: '已暂停', value: '4', elTagType: 'warning' }
]
const typeOptions = computed(() => (autotest_project_type?.value?.length ? autotest_project_type.value : fallbackTypeOptions))
const statusOptions = computed(() => (autotest_project_status?.value?.length ? autotest_project_status.value : fallbackStatusOptions))

const tableRef = ref()
const formRef = ref()
const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const total = ref(0)
const query = reactive({ pageNum: 1, pageSize: 15, keyword: undefined, status: undefined, type: undefined })
const dialogVisible = ref(false)
const userOptions = ref([])
const devProjectOptions = ref([])
const devLoading = ref(false)
const selectedDevSno = ref('')
const dateRange = ref([])
const form = reactive({
  pSid: undefined,
  pName: '',
  pSno: '',
  pType: '',
  pStatus: '1',
  pManager: '',
  managerIds: [],
  pStartTime: null,
  pEndTime: null,
  pDesc: '',
  pDevName: '',
  pDevSno: '',
  pDevInfo: ''
})
const rules = {
  pName: [{ required: true, message: '项目名称不能为空', trigger: 'blur' }],
  pType: [{ required: true, message: '请选择项目类型', trigger: 'change' }],
  pStatus: [{ required: true, message: '请选择项目阶段', trigger: 'change' }],
  managerIds: [{ type: 'array', required: true, message: '请选择项目经理', trigger: 'change' }]
}

function dictOptions(options) {
  return Array.isArray(options) ? options : options?.value || []
}
function dictLabel(options, value) {
  return dictOptions(options).find(item => item.value === value)?.label || value || '-'
}
function tagType(options, value) {
  return dictOptions(options).find(item => item.value === value)?.elTagType || 'info'
}
function indexMethod(index) {
  return (query.pageNum - 1) * query.pageSize + index + 1
}
function formatDate(value) {
  if (!value) return ''
  return String(value).replace('T', ' ').slice(0, 10)
}
function formatRange(row) {
  if (!row.pStartTime && !row.pEndTime) return '-'
  return `${formatDate(row.pStartTime) || '-'} - ${formatDate(row.pEndTime) || '-'}`
}

function load() {
  loading.value = true
  listProjects(query)
    .then(res => {
      rows.value = res.rows || []
      total.value = res.total || 0
    })
    .finally(() => { loading.value = false })
}
function handleQuery() { query.pageNum = 1; load() }
function resetQuery() {
  query.keyword = undefined
  query.status = undefined
  query.type = undefined
  query.pageNum = 1
  load()
}

async function loadUsers() {
  if (userOptions.value.length) return
  const res = await listProjectUsers()
  userOptions.value = res.data || []
}

async function searchDevProjects(keyword) {
  devLoading.value = true
  try {
    const res = await listDevProjects(keyword || '')
    devProjectOptions.value = res.data || []
  } finally {
    devLoading.value = false
  }
}

function handleDevChange(sno) {
  const item = devProjectOptions.value.find(option => option.devSno === sno)
  if (item) {
    form.pDevName = item.devName
    form.pDevSno = item.devSno
    form.pDevInfo = item.devInfo || ''
  } else {
    form.pDevName = ''
    form.pDevSno = ''
    form.pDevInfo = ''
  }
}

function resetForm() {
  Object.assign(form, {
    pSid: undefined,
    pName: '',
    pSno: '',
    pType: '',
    pStatus: '1',
    pManager: '',
    managerIds: [],
    pStartTime: null,
    pEndTime: null,
    pDesc: '',
    pDevName: '',
    pDevSno: '',
    pDevInfo: ''
  })
  dateRange.value = []
  selectedDevSno.value = ''
  devProjectOptions.value = []
}

async function openAdd() {
  resetForm()
  await loadUsers()
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function openEdit(row) {
  await loadUsers()
  const res = await getProject(row.pSid)
  const detail = res.data || {}
  resetForm()
  Object.assign(form, {
    ...detail,
    managerIds: detail.managerIds || String(detail.pManager || '').split(',').filter(Boolean)
  })
  dateRange.value = [formatDate(detail.pStartTime), formatDate(detail.pEndTime)].filter(Boolean)
  if (detail.pDevSno) {
    selectedDevSno.value = detail.pDevSno
    devProjectOptions.value = [{
      devName: detail.pDevName || detail.pDevSno,
      devSno: detail.pDevSno,
      devInfo: detail.pDevInfo || ''
    }]
  }
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

function saveProject() {
  formRef.value.validate(valid => {
    if (!valid) return
    saving.value = true
    const payload = {
      ...form,
      pManager: form.managerIds.join(','),
      pStartTime: dateRange.value?.[0] || null,
      pEndTime: dateRange.value?.[1] || null
    }
    const request = form.pSid ? updateProject : addProject
    request(payload)
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        dialogVisible.value = false
        load()
      })
      .finally(() => { saving.value = false })
  })
}

function handleDelete(row) {
  proxy.$modal.confirm(`确认删除项目“${row.pName}”吗？`).then(() => delProjects(row.pSid)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    load()
  })
}

load()
</script>

<style scoped>
.project-page { padding: 16px; }
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.refresh-btn { margin-left: auto; }
</style>
