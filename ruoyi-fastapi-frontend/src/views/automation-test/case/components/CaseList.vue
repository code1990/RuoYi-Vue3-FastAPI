<template>
  <div class="case-manage">
    <template v-if="viewMode === 'list'">
      <div class="split-layout">
        <aside class="tree-panel">
          <div class="tree-header">
            <span class="panel-title">用例目录</span>
            <el-button link type="primary" icon="Plus" v-hasPermi="['autotest:case:add']" @click="openAddNode">新增目录</el-button>
          </div>
          <el-input v-model="treeKeyword" size="small" clearable placeholder="请输入目录名称" class="tree-search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-tree
            ref="treeRef"
            v-loading="treeLoading"
            :data="treeData"
            node-key="id"
            default-expand-all
            highlight-current
            :expand-on-click-node="false"
            :filter-node-method="filterNode"
            :current-node-key="selectedNodeId"
            class="case-tree"
            @node-click="handleNodeClick"
          >
            <template #default="{ data }">
              <span class="tree-node">
                <span class="tree-node-label"><el-icon><Folder /></el-icon><span class="tree-name">{{ data.name }}</span></span>
                <span class="tree-node-right">
                  <el-button link type="primary" size="small" icon="Edit" title="重命名" v-hasPermi="['autotest:case:edit']" @click.stop="openEditNode(data)" />
                  <el-button link type="danger" size="small" icon="Delete" title="删除目录" v-hasPermi="['autotest:case:remove']" @click.stop="handleDeleteNode(data)" />
                  <el-tag size="small" type="info" round>{{ data.count }}</el-tag>
                </span>
              </span>
            </template>
          </el-tree>
        </aside>

        <section class="content-panel">
          <el-form :inline="true" :model="query" class="query-form">
            <el-form-item label="用例名称">
              <el-input v-model="query.name" clearable placeholder="请输入用例名称" @keyup.enter="handleQuery" />
            </el-form-item>
            <el-form-item label="用例类型">
              <el-select v-model="query.tcType" clearable placeholder="全部类型" style="width: 130px">
                <el-option v-for="item in caseTypeOptions" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
              <el-button icon="Refresh" @click="resetQuery">重置</el-button>
            </el-form-item>
          </el-form>

          <div class="toolbar">
            <el-button type="primary" icon="Plus" v-hasPermi="['autotest:case:add']" @click="openAdd">新增</el-button>
            <el-button type="success" plain v-hasPermi="['autotest:case:execute']" :disabled="!selectedIds.length" @click="handleRunSelected">立即执行</el-button>
            <el-button icon="Clock" @click="openRunHistory">执行历史</el-button>
            <el-button v-hasPermi="['autotest:case:tag']" :disabled="!selectedIds.length" @click="openTagDialog">设置标签</el-button>
            <el-button type="danger" plain icon="Delete" v-hasPermi="['autotest:case:remove']" :disabled="!selectedIds.length" @click="handleBatchDelete">删除</el-button>
            <el-button @click="proxy.$modal.msg('手工转自动化功能待接入')">手工转自动化</el-button>
            <el-button @click="proxy.$modal.msg('映射规则配置功能待接入')">映射规则配置</el-button>
            <el-button class="refresh-btn" link icon="Refresh" title="刷新" @click="refreshData" />
          </div>

          <el-table ref="tableRef" v-loading="loading" :data="rows" border @selection-change="handleSelectionChange">
            <el-table-column type="selection" width="50" align="center" />
            <el-table-column type="index" label="序号" width="65" align="center" :index="indexMethod" />
            <el-table-column label="用例名称" min-width="240" show-overflow-tooltip>
              <template #default="{ row }">
                <span class="case-name-cell">
                  <span class="status-dot" :class="`status-${row.tcStatus}`" />
                  <el-button link type="primary" @click="openEdit(row)">{{ row.tcName }}</el-button>
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="tcSno" label="用例编号" width="130" show-overflow-tooltip />
            <el-table-column prop="tcDesc" label="用例描述" min-width="180" show-overflow-tooltip />
            <el-table-column label="类型" width="90" align="center">
              <template #default="{ row }">{{ optionLabel(caseTypeOptions, row.tcType) }}</template>
            </el-table-column>
            <el-table-column prop="stepCount" label="步骤数量" width="90" align="center" />
            <el-table-column prop="systemName" label="系统名称" width="130" show-overflow-tooltip />
            <el-table-column prop="mcNo" label="手工用例编号" width="130" show-overflow-tooltip />
            <el-table-column label="标签" min-width="150">
              <template #default="{ row }">
                <el-tag v-for="tag in row.tags || []" :key="tag" size="small" class="tag-item">{{ tag }}</el-tag>
                <span v-if="!(row.tags || []).length">-</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="220" fixed="right" align="center">
              <template #default="{ row }">
                <el-button link type="primary" v-hasPermi="['autotest:case:edit']" @click="openEdit(row)">编辑</el-button>
                <el-button link type="primary" v-hasPermi="['autotest:case:copy']" @click="handleCopy(row)">复制</el-button>
                <el-button link type="danger" v-hasPermi="['autotest:case:remove']" @click="handleDelete(row)">删除</el-button>
                <el-button link type="primary" @click="proxy.$modal.msg('用例追踪功能待接入')">追踪</el-button>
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
        </section>
      </div>
    </template>

    <template v-else>
      <div class="edit-header">
        <el-button @click="viewMode = 'list'">返回</el-button>
      </div>
      <div class="case-edit-layout">
        <el-card shadow="never" class="edit-card basic-card">
          <template v-if="activeStep">
            <div class="step-edit-header">
              <div class="section-title">编辑步骤</div>
              <el-button link type="primary" @click="expandedStepKey = ''">返回用例信息</el-button>
            </div>
            <el-form label-width="90px">
              <el-form-item label="用例名称">
                <div class="readonly-text">{{ form.tcName || '-' }}</div>
              </el-form-item>
              <el-form-item label="步骤">
                <div class="step-binding">
                  <el-input v-model="activeStep.tcsName" maxlength="500" placeholder="请输入步骤名称" class="step-name-input" />
                  <span class="binding-sep">|</span>
                  <el-select
                    v-model="activeStep.tcsExtId"
                    filterable
                    clearable
                    placeholder="请选择关联函数"
                    class="step-function-select"
                    @change="handleStepFunctionChange(activeStep)"
                  >
                    <el-option v-for="item in functionOptions" :key="item.id" :label="`${item.cusNameZh || item.cusName}（${item.cusName}）`" :value="item.id" />
                  </el-select>
                </div>
              </el-form-item>
              <el-form-item label="备注">
                <el-input v-model="activeStep.tcsRemark" maxlength="500" placeholder="请输入步骤备注" />
              </el-form-item>
            </el-form>

            <div class="param-section-header">
              <span class="param-section-title">输入参数</span>
            </div>
            <el-table :data="activeStepInputParams" border size="small" class="step-param-table">
              <el-table-column label="参数名称" min-width="150">
                <template #default="{ row }">{{ row.cusParaNameZh || row.tcsParaName }}</template>
              </el-table-column>
              <el-table-column label="参数值" min-width="180">
                <template #default="{ row }"><el-input v-model="row.tcsDataReq" size="small" placeholder="请输入参数值" /></template>
              </el-table-column>
              <el-table-column label="参数说明" min-width="180" show-overflow-tooltip>
                <template #default="{ row }">{{ row._paraDesc || row.tcsParaNameZh || '-' }}</template>
              </el-table-column>
              <el-table-column label="操作" width="70" align="center">
                <template #default="{ row }">
                  <el-button link type="danger" size="small" icon="Delete" @click="removeStepPara(activeStep, row)" />
                </template>
              </el-table-column>
            </el-table>

            <div class="param-section-header">
              <span class="param-section-title">输出参数</span>
              <span class="param-section-sub">校验规则</span>
            </div>
            <el-table :data="activeStepOutputParams" border size="small" class="step-param-table">
              <el-table-column label="参数名称" min-width="130">
                <template #default="{ row }">{{ row.cusParaNameZh || row.tcsParaName }}</template>
              </el-table-column>
              <el-table-column label="比较关系" width="120">
                <template #default="{ row }">
                  <el-select v-model="row.tcsOperator" size="small" style="width: 100%">
                    <el-option v-for="op in operatorOptions" :key="op" :label="op" :value="op" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="校验值" min-width="160">
                <template #default="{ row }"><el-input v-model="row.tcsExpectation" size="small" placeholder="请输入校验值" /></template>
              </el-table-column>
              <el-table-column label="数据精度" width="100">
                <template #default="{ row }"><el-input v-model="row.tcsPrecision" size="small" placeholder="精度" /></template>
              </el-table-column>
              <el-table-column label="操作" width="70" align="center">
                <template #default="{ row }">
                  <el-button link type="danger" size="small" icon="Delete" @click="removeStepPara(activeStep, row)" />
                </template>
              </el-table-column>
            </el-table>
          </template>
          <template v-else>
            <div class="section-title">基本信息</div>
            <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
              <el-row :gutter="16">
                <el-col :span="8">
                  <el-form-item label="用例ID">
                    <el-input :model-value="form.tcSid || ''" readonly placeholder="保存后自动生成" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="用例名称" prop="tcName">
                    <el-input v-model="form.tcName" maxlength="500" placeholder="请输入用例名称" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="所属层级" prop="tcTreeNode">
                    <el-input :model-value="selectedNodePath" readonly placeholder="请选择所属层级" class="clickable-input" @click="nodeDialogVisible = true" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="分组状态">
                    <el-select v-model="form.groupStatus" clearable filterable allow-create placeholder="请选择" style="width: 100%">
                      <el-option v-for="item in groupStatusOptions" :key="item" :label="item" :value="item" />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="交易时间">
                    <el-select v-model="form.tcTransactionType" clearable filterable allow-create placeholder="请选择" style="width: 100%">
                      <el-option v-for="item in transactionTimeOptions" :key="item" :label="item" :value="item" />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="执行级别">
                    <el-select v-model="form.tcPriorityType" clearable placeholder="请选择" style="width: 100%">
                      <el-option v-for="item in priorityOptions" :key="item" :label="item" :value="item" />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="执行标记">
                    <el-select v-model="form.execMark" clearable filterable allow-create placeholder="请选择" style="width: 100%">
                      <el-option v-for="item in execMarkOptions" :key="item" :label="item" :value="item" />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="系统名称">
                    <el-select v-model="form.systemName" clearable filterable allow-create placeholder="请选择" style="width: 100%">
                      <el-option v-for="item in systemNameOptions" :key="item" :label="item" :value="item" />
                    </el-select>
                  </el-form-item>
                </el-col>
              </el-row>
              <el-form-item label="用例描述">
                <el-input v-model="form.tcDesc" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="请输入用例描述" />
              </el-form-item>
            </el-form>
          </template>
        </el-card>

        <el-card shadow="never" class="edit-card steps-panel">
          <div class="steps-header">
            <div class="steps-title-wrap">
              <el-checkbox :model-value="allStepsChecked" :indeterminate="someStepsChecked" @change="toggleAllSteps" @click.stop />
              <span class="section-title steps-title">用例步骤</span>
              <el-tag size="small" type="info" round>{{ (form.steps || []).length }}</el-tag>
            </div>
            <div class="steps-header-actions">
              <el-button link type="primary" size="small" icon="Plus" title="添加步骤" @click="addStep" />
              <el-button link type="danger" size="small" icon="Delete" title="删除选中步骤" :disabled="!selectedStepKeys.length" @click="removeSelectedSteps" />
            </div>
          </div>
          <el-empty v-if="!(form.steps || []).length" description="暂无步骤，请添加用例步骤" :image-size="60" />
          <div class="step-list">
            <div
              v-for="(step, stepIndex) in form.steps || []"
              :key="step._key || step.id || stepIndex"
              class="step-item"
              :class="{ active: expandedStepKey === stepKey(step, stepIndex) }"
            >
              <div class="step-item-header" @click="selectStep(step, stepIndex)">
                <el-checkbox
                  :model-value="selectedStepKeys.includes(stepKey(step, stepIndex))"
                  @click.stop
                  @change="value => toggleStepCheck(step, stepIndex, value)"
                />
                <span class="step-no">{{ stepNo(stepIndex) }}</span>
                <div class="step-info">
                  <div class="step-name">{{ step.tcsName || '未命名步骤' }}</div>
                  <div class="step-summary">{{ stepSummary(step) }}</div>
                </div>
                <el-tag size="small" :type="stepTypeTagType(step.tcsType)" class="step-type-tag">{{ optionLabel(stepTypeOptions, step.tcsType) }}</el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </div>
      <div class="action-bar">
        <el-button type="primary" :loading="saving" @click="saveCase">保存</el-button>
      </div>
    </template>

    <el-dialog v-model="nodeDialogVisible" title="选择所属层级" width="420px">
      <el-tree :data="treeData" node-key="id" default-expand-all highlight-current :current-node-key="form.tcTreeNode" :expand-on-click-node="false" @node-click="selectFormNode">
        <template #default="{ data }"><span>{{ data.name }}</span></template>
      </el-tree>
      <template #footer><el-button @click="nodeDialogVisible = false">取消</el-button></template>
    </el-dialog>

    <el-dialog v-model="treeDialogVisible" :title="treeForm.id ? '重命名目录' : '新增目录'" width="460px">
      <el-form ref="treeFormRef" :model="treeForm" :rules="treeRules" label-width="90px">
        <el-form-item v-if="!treeForm.id" label="上级目录">
          <el-tree-select v-model="treeForm.parentId" :data="treeData" :props="{ label: 'name', children: 'children' }" node-key="id" check-strictly default-expand-all clearable placeholder="不选则为根目录" style="width: 100%" />
        </el-form-item>
        <el-form-item label="目录名称" prop="name"><el-input v-model="treeForm.name" maxlength="500" placeholder="请输入目录名称" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="treeDialogVisible = false">取消</el-button><el-button type="primary" :loading="treeSaving" @click="saveTreeNode">保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="tagVisible" title="设置标签" width="520px">
      <el-form label-width="80px">
        <el-form-item label="已选用例"><span>{{ selectedIds.length }} 个</span></el-form-item>
        <el-form-item label="标签">
          <el-select v-model="tagNames" multiple filterable allow-create default-first-option placeholder="输入标签后回车" style="width: 100%">
            <el-option v-for="tag in tagNames" :key="tag" :label="tag" :value="tag" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="tagVisible = false">取消</el-button><el-button type="primary" @click="saveTags">确定</el-button></template>
    </el-dialog>

    <el-dialog v-model="historyVisible" title="执行历史" width="960px">
      <el-table v-loading="historyLoading" :data="historyRows" border size="small">
        <el-table-column prop="testrunno" label="执行编号" width="180" />
        <el-table-column prop="name" label="名称" min-width="200" show-overflow-tooltip />
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">{{ runStatusLabel(row.status) }}</template>
        </el-table-column>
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

<script setup name="AutoTestCaseList">
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { Delete, Edit, Folder, Plus, Search } from '@element-plus/icons-vue'
import { getAutoTestFunction, listAutoTestFunctions } from '@/api/autotest/function'
import {
  addCase,
  addCaseTree,
  copyCase,
  delCases,
  delCaseTree,
  getCase,
  listCaseTree,
  listCases,
  listRunHistory,
  runCaseOrSet,
  setCaseTags,
  updateCase,
  updateCaseTree
} from '@/api/autotest/case'

const { proxy } = getCurrentInstance()
const caseTypeOptions = [
  { label: '接口', value: 1 },
  { label: 'UI', value: 2 },
  { label: '功能', value: 3 }
]
const priorityOptions = ['P0', 'P1', 'P2', 'P3']
const operatorOptions = ['==', '!=', '>', '>=', '<', '<=', 'contains', 'notNull']
const groupStatusOptions = ['未分组', '已分组', 'KDJ策略测试']
const transactionTimeOptions = ['T+0', 'T+1', 'T+2']
const execMarkOptions = ['策略冒烟', '冒烟', '回归', '全量']
const systemNameOptions = ['行情系统', '交易系统', '公共平台', '核心业务系统']
const stepTypeOptions = [
  { label: '函数', value: 1 },
  { label: '接口', value: 2 },
  { label: 'UI', value: 3 },
  { label: '其他', value: 4 }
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

const treeRef = ref()
const tableRef = ref()
const formRef = ref()
const treeFormRef = ref()
const treeLoading = ref(false)
const treeKeyword = ref('')
const treeData = ref([])
const selectedNodeId = ref('')
const loading = ref(false)
const saving = ref(false)
const treeSaving = ref(false)
const rows = ref([])
const total = ref(0)
const selectedIds = ref([])
const selectedRows = ref([])
const viewMode = ref('list')
const expandedStepKey = ref('')
const selectedStepKeys = ref([])
const functionOptions = ref([])
const functionParamCache = reactive({})
const query = reactive({ pageNum: 1, pageSize: 15, name: undefined, tcType: undefined, treeNodeId: undefined })

const form = reactive({
  tcSid: undefined,
  tcName: '',
  tcTreeNode: '',
  tcType: 1,
  tcSno: '',
  tcDesc: '',
  tcStatus: 1,
  tcPriorityType: 'P1',
  tcTransactionType: '',
  groupStatus: '',
  execMark: '',
  systemName: '',
  tcTags: '',
  projectId: '517',
  steps: []
})
const rules = {
  tcName: [{ required: true, message: '用例名称不能为空', trigger: 'blur' }],
  tcTreeNode: [{ required: true, message: '请选择所属层级', trigger: 'change' }],
  tcType: [{ required: true, message: '请选择用例类型', trigger: 'change' }]
}
const nodeDialogVisible = ref(false)
const treeDialogVisible = ref(false)
const treeForm = reactive({ id: undefined, parentId: undefined, name: '', projectId: '517' })
const treeRules = { name: [{ required: true, message: '目录名称不能为空', trigger: 'blur' }] }

const tagVisible = ref(false)
const tagNames = ref([])
const historyVisible = ref(false)
const historyLoading = ref(false)
const historyRows = ref([])
const historyTotal = ref(0)
const historyQuery = reactive({ pageNum: 1, pageSize: 15 })

const selectedNodePath = computed(() => findNodePath(treeData.value, form.tcTreeNode) || selectedNodeId.value)
const allStepsChecked = computed(() => (form.steps || []).length > 0 && selectedStepKeys.value.length === (form.steps || []).length)
const someStepsChecked = computed(() => selectedStepKeys.value.length > 0 && selectedStepKeys.value.length < (form.steps || []).length)
const activeStep = computed(() => (form.steps || []).find((step, index) => stepKey(step, index) === expandedStepKey.value))
const activeStepInputParams = computed(() => (activeStep.value?.paras || []).filter(para => (para.tcsIoType || '').toLowerCase() === 'in'))
const activeStepOutputParams = computed(() => (activeStep.value?.paras || []).filter(para => (para.tcsIoType || '').toLowerCase() !== 'in'))

function findNode(nodes, nodeId) {
  for (const node of nodes || []) {
    if (node.id === nodeId) return node
    const found = findNode(node.children || [], nodeId)
    if (found) return found
  }
  return null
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
  return !value || (data.name || '').toLowerCase().includes(value.toLowerCase())
}

watch(treeKeyword, value => treeRef.value?.filter(value))

function indexMethod(index) {
  return (query.pageNum - 1) * query.pageSize + index + 1
}

function loadTree() {
  treeLoading.value = true
  listCaseTree()
    .then(res => {
      treeData.value = res.data || []
      if (!selectedNodeId.value || !findNode(treeData.value, selectedNodeId.value)) {
        selectedNodeId.value = treeData.value[0]?.id || ''
        query.treeNodeId = selectedNodeId.value || undefined
        query.pageNum = 1
        load()
      }
      nextTick(() => treeRef.value?.setCurrentKey(selectedNodeId.value || null))
    })
    .finally(() => { treeLoading.value = false })
}

function handleNodeClick(data) {
  selectedNodeId.value = data.id
  query.treeNodeId = data.id
  query.pageNum = 1
  load()
}

function load() {
  loading.value = true
  listCases(query)
    .then(res => {
      rows.value = res.rows || []
      total.value = res.total || 0
      selectedIds.value = []
      selectedRows.value = []
      nextTick(() => tableRef.value?.clearSelection())
    })
    .finally(() => { loading.value = false })
}

function handleQuery() {
  query.pageNum = 1
  load()
}

function resetQuery() {
  query.name = undefined
  query.tcType = undefined
  query.pageNum = 1
  load()
}

function refreshData() {
  loadTree()
  load()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  selectedIds.value = selection.map(item => item.tcSid)
}

function resetForm() {
  expandedStepKey.value = ''
  selectedStepKeys.value = []
  Object.assign(form, {
    tcSid: undefined,
    tcName: '',
    tcTreeNode: selectedNodeId.value || '',
    tcType: 1,
    tcSno: '',
    tcDesc: '',
    tcStatus: 1,
    tcPriorityType: 'P1',
    tcTransactionType: '',
    groupStatus: '',
    execMark: '',
    systemName: '',
    tcTags: '',
    projectId: '517',
    steps: []
  })
}

function openAdd() {
  resetForm()
  viewMode.value = 'edit'
  nextTick(() => formRef.value?.clearValidate())
}

function openEdit(row) {
  getCase(row.tcSid).then(res => {
    const detail = res.data || {}
    resetForm()
    expandedStepKey.value = ''
    Object.assign(form, {
      ...detail,
      tcTags: detail.tcTags || '',
      steps: (detail.steps || []).map(step => ({
        ...step,
        _key: step.id || `${Date.now()}-${Math.random()}`,
        paras: (step.paras || []).map(para => ({ ...para }))
      }))
    })
    expandedStepKey.value = ''
    Promise.all((form.steps || []).filter(step => step.tcsExtId).map(step => syncStepParams(step, false)))
    viewMode.value = 'edit'
    nextTick(() => formRef.value?.clearValidate())
  })
}

function selectFormNode(data) {
  form.tcTreeNode = data.id
  nodeDialogVisible.value = false
  formRef.value?.clearValidate('tcTreeNode')
}

function stepKey(step, index) {
  return step._key || step.id || index
}

function selectStep(step, index) {
  expandedStepKey.value = stepKey(step, index)
}

function addStep() {
  const key = `${Date.now()}-${Math.random()}`
  form.steps.push({
    _key: key,
    id: undefined,
    tcsName: '',
    tcsType: 1,
    tcsExtId: '',
    tcsIsEnable: 1,
    paras: []
  })
  expandedStepKey.value = key
}

function removeStep(index) {
  const removed = form.steps[index]
  if (removed) {
    const key = stepKey(removed, index)
    if (key === expandedStepKey.value) expandedStepKey.value = ''
    selectedStepKeys.value = selectedStepKeys.value.filter(item => item !== key)
  }
  form.steps.splice(index, 1)
}

function toggleStepCheck(step, index, value) {
  const key = stepKey(step, index)
  if (value) {
    if (!selectedStepKeys.value.includes(key)) selectedStepKeys.value.push(key)
  } else {
    selectedStepKeys.value = selectedStepKeys.value.filter(item => item !== key)
  }
}

function toggleAllSteps(value) {
  selectedStepKeys.value = value ? (form.steps || []).map((step, index) => stepKey(step, index)) : []
}

function removeSelectedSteps() {
  if (!selectedStepKeys.value.length) return
  form.steps = (form.steps || []).filter((step, index) => !selectedStepKeys.value.includes(stepKey(step, index)))
  selectedStepKeys.value = []
  expandedStepKey.value = ''
}

function stepSummary(step) {
  const func = functionOptions.value.find(item => item.id === step.tcsExtId)
  const funcName = func ? (func.cusNameZh || func.cusName) : ''
  const inputs = (step.paras || []).filter(para => (para.tcsIoType || '').toLowerCase() === 'in' && (para.tcsParaName || para.tcsDataReq))
  const inputSummary = inputs.map(para => `${para.tcsParaName}=${para.tcsDataReq}`).join('，')
  return [funcName, inputSummary].filter(Boolean).join(' · ') || '未关联函数'
}

function loadFunctionOptions() {
  return listAutoTestFunctions({ pageNum: 1, pageSize: 500 }).then(res => {
    functionOptions.value = (res.rows || []).map(item => ({ id: item.id, cusName: item.cusName, cusNameZh: item.cusNameZh }))
  })
}

function ensureFunctionDetail(functionId) {
  if (!functionId) return Promise.resolve([])
  if (functionParamCache[functionId]) return Promise.resolve(functionParamCache[functionId])
  return getAutoTestFunction(functionId).then(res => {
    functionParamCache[functionId] = res.data?.params || []
    return functionParamCache[functionId]
  })
}

function syncStepParams(step, forceReset = false) {
  if (!step.tcsExtId) {
    step.paras = []
    return Promise.resolve()
  }
  return ensureFunctionDetail(step.tcsExtId).then(params => {
    const existing = forceReset ? [] : (step.paras || [])
    const inRows = []
    const outRows = []
    ;(params || []).forEach(param => {
      const ioType = (param.cusParaIoType || '').toLowerCase() === 'out' ? 'Out' : 'In'
      const old = existing.find(item => item.tcsFunctionParaId === param.cusInParaSid || ((item.tcsParaName || '') === param.cusParaName && (item.tcsIoType || '').toLowerCase() === ioType.toLowerCase()))
      const base = {
        tcsSid: old?.tcsSid,
        tcsParaName: param.cusParaName,
        cusParaNameZh: param.cusParaNameZh || param.cusParaName,
        _paraDesc: param.cusParaDesc || param.cusParaNameZh || '',
        tcsIoType: ioType,
        tcsControlType: param.cusControlType || 'input',
        tcsFunctionParaId: param.cusInParaSid
      }
      if (ioType === 'In') {
        inRows.push({ ...base, tcsDataReq: old?.tcsDataReq ?? (param.cusParaDefaultValue || ''), tcsExpectation: '', tcsOperator: 'equals', tcsPrecision: '' })
      } else {
        outRows.push({ ...base, tcsDataReq: '', tcsExpectation: old?.tcsExpectation ?? '', tcsOperator: old?.tcsOperator || '==', tcsPrecision: old?.tcsPrecision ?? (param.cusParaLength || '') })
      }
    })
    step.paras = [...inRows, ...outRows]
  })
}

function handleStepFunctionChange(step) {
  syncStepParams(step, true)
}

function removeStepPara(step, row) {
  const index = (step.paras || []).indexOf(row)
  if (index >= 0) step.paras.splice(index, 1)
}

function stepTypeTagType(type) {
  return { 1: 'primary', 2: 'success', 3: 'warning' }[type] || 'info'
}

function moveStep(index, offset) {
  const target = index + offset
  if (target < 0 || target >= form.steps.length) return
  const [step] = form.steps.splice(index, 1)
  form.steps.splice(target, 0, step)
}

function stepNo(index) {
  return `S${String(index + 1).padStart(2, '0')}`
}

function addPara(step) {
  if (!step.paras) step.paras = []
  step.paras.push({
    tcsSid: undefined,
    tcsParaName: '',
    tcsIoType: 'In',
    tcsDataReq: '',
    tcsExpectation: '',
    tcsOperator: 'equals',
    tcsControlType: 'input'
  })
}

function removePara(step, row) {
  const index = (step.paras || []).indexOf(row)
  if (index >= 0) step.paras.splice(index, 1)
}

function submitCase() {
  saving.value = true
  const payload = {
    ...form,
    steps: (form.steps || []).map((step, index) => ({
      id: step.id,
      tcsExtId: step.tcsExtId,
      tcsName: step.tcsName,
      tcsRemark: step.tcsRemark,
      tcsType: step.tcsType,
      tcsSort: index + 1,
      tcsSortStr: stepNo(index),
      tcsIsEnable: step.tcsIsEnable,
      paras: (step.paras || []).map(para => ({
        tcsSid: para.tcsSid,
        tcsParaName: para.tcsParaName,
        tcsDataReq: para.tcsDataReq,
        tcsExpectation: para.tcsExpectation,
        tcsFunctionParaId: para.tcsFunctionParaId,
        tcsIoType: para.tcsIoType,
        tcsOperator: para.tcsOperator,
        tcsPrecision: para.tcsPrecision,
        tcsControlType: para.tcsControlType,
        tcsSync: para.tcsSync || 0
      }))
    }))
  }
  const request = form.tcSid ? updateCase : addCase
  request(payload)
    .then(() => {
      proxy.$modal.msgSuccess('保存成功')
      viewMode.value = 'list'
      loadTree()
      load()
    })
    .finally(() => { saving.value = false })
}

function saveCase() {
  if (!formRef.value) {
    submitCase()
    return
  }
  formRef.value.validate(valid => {
    if (valid) submitCase()
  })
}

function handleCopy(row) {
  proxy.$modal.confirm(`确认复制用例“${row.tcName}”吗？`).then(() => copyCase(row.tcSid)).then(() => {
    proxy.$modal.msgSuccess('复制成功')
    loadTree()
    load()
  })
}

function handleDelete(row) {
  proxy.$modal.confirm(`确认删除用例“${row.tcName}”吗？`).then(() => delCases(row.tcSid)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    loadTree()
    load()
  })
}

function handleBatchDelete() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认删除选中的 ${selectedIds.value.length} 个用例吗？`).then(() => delCases(selectedIds.value.join(','))).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    loadTree()
    load()
  })
}

function handleRunSelected() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认立即执行选中的 ${selectedIds.value.length} 个用例吗？`).then(async () => {
    for (const tcSid of selectedIds.value) {
      await runCaseOrSet({ targetType: 'case', targetId: tcSid, envId: 'test', agentIds: '56', projectId: '517' })
    }
    proxy.$modal.msgSuccess('执行任务已创建')
    openRunHistory()
  })
}

function openTagDialog() {
  const first = selectedRows.value[0] || {}
  tagNames.value = [...(first.tags || [])]
  tagVisible.value = true
}

function saveTags() {
  setCaseTags({ ids: selectedIds.value, tags: tagNames.value }).then(() => {
    proxy.$modal.msgSuccess('标签已更新')
    tagVisible.value = false
    load()
  })
}

function openAddNode() {
  Object.assign(treeForm, { id: undefined, parentId: selectedNodeId.value || undefined, name: '', projectId: '517' })
  treeDialogVisible.value = true
  nextTick(() => treeFormRef.value?.clearValidate())
}

function openEditNode(data) {
  Object.assign(treeForm, { id: data.id, parentId: data.parentId, name: data.name, projectId: data.projectId })
  treeDialogVisible.value = true
  nextTick(() => treeFormRef.value?.clearValidate())
}

function saveTreeNode() {
  treeFormRef.value.validate(valid => {
    if (!valid) return
    treeSaving.value = true
    const request = treeForm.id ? updateCaseTree : addCaseTree
    request({ ...treeForm })
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        treeDialogVisible.value = false
        loadTree()
      })
      .finally(() => { treeSaving.value = false })
  })
}

function handleDeleteNode(data) {
  proxy.$modal.confirm(`确认删除目录“${data.name}”吗？目录下存在子目录或用例时无法删除。`).then(() => delCaseTree(data.id)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    if (selectedNodeId.value === data.id) {
      selectedNodeId.value = ''
      query.treeNodeId = undefined
    }
    loadTree()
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

loadTree()
loadFunctionOptions()
</script>

<style scoped>
.split-layout { display: flex; gap: 16px; min-height: calc(100vh - 190px); }
.tree-panel { width: 270px; flex-shrink: 0; border: 1px solid var(--el-border-color-lighter); border-radius: 4px; padding: 12px; display: flex; flex-direction: column; background: var(--el-bg-color); }
.tree-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.panel-title { font-size: 15px; font-weight: 600; }
.tree-search { margin-bottom: 10px; }
.case-tree { flex: 1; overflow: auto; min-height: 240px; }
.tree-node { flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 6px; overflow: hidden; }
.tree-node-label { display: flex; align-items: center; gap: 5px; min-width: 0; }
.tree-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-right { display: flex; align-items: center; gap: 2px; opacity: 0; transition: opacity 0.15s; }
.tree-node:hover .tree-node-right, .el-tree-node.is-current .tree-node-right { opacity: 1; }
.content-panel { flex: 1; min-width: 0; }
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
.refresh-btn { margin-left: auto; }
.case-name-cell { display: inline-flex; align-items: center; gap: 6px; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; background: #94a3b8; display: inline-block; }
.status-dot.status-2 { background: #f59e0b; }
.status-dot.status-3 { background: #22c55e; }
.tag-item { margin: 2px 4px 2px 0; }
.edit-header { display: flex; justify-content: flex-end; margin-bottom: 10px; }
.edit-title { font-size: 16px; font-weight: 600; }
.edit-card { margin-bottom: 12px; }
.section-title { font-size: 15px; font-weight: 600; margin-bottom: 14px; }
.clickable-input :deep(input) { cursor: pointer; }
.case-edit-layout { display: flex; gap: 16px; align-items: flex-start; }
.basic-card { flex: 1; min-width: 0; }
.steps-panel { width: 360px; flex-shrink: 0; max-height: calc(100vh - 170px); overflow: auto; }
.steps-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.steps-title-wrap { display: flex; align-items: center; gap: 8px; }
.steps-title { margin-bottom: 0; }
.steps-header-actions { display: flex; align-items: center; gap: 2px; }
.step-list { display: flex; flex-direction: column; gap: 8px; }
.step-item { border: 1px solid var(--el-border-color-lighter); border-radius: 6px; background: var(--el-bg-color); overflow: hidden; }
.step-item.active { border-color: var(--el-color-primary-light-5); box-shadow: 0 0 0 1px var(--el-color-primary-light-7); }
.step-item-header { display: flex; align-items: center; gap: 8px; padding: 10px; cursor: pointer; }
.step-item-header:hover { background: var(--el-fill-color-light); }
.step-no { width: 34px; height: 28px; border-radius: 14px; background: var(--el-color-primary); color: #fff; font-size: 11px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; }
.step-info { flex: 1; min-width: 0; }
.step-name { font-weight: 600; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.step-summary { margin-top: 3px; color: var(--el-text-color-secondary); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.step-type-tag { flex-shrink: 0; }
.step-detail { padding: 10px; border-top: 1px solid var(--el-border-color-lighter); background: var(--el-fill-color-ultra-light); }
.detail-actions { display: flex; justify-content: flex-end; gap: 4px; margin-bottom: 6px; }
.step-para-header { display: flex; align-items: center; justify-content: space-between; margin: 4px 0 8px; font-size: 13px; color: var(--el-text-color-secondary); }
.step-edit-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.step-edit-header .section-title { margin-bottom: 0; }
.readonly-text { min-height: 32px; line-height: 32px; color: var(--el-text-color-regular); }
.step-binding { display: flex; align-items: center; gap: 8px; width: 100%; }
.step-name-input { width: 40%; flex-shrink: 0; }
.binding-sep { color: var(--el-text-color-secondary); }
.step-function-select { flex: 1; min-width: 0; }
.param-section-header { display: flex; align-items: center; gap: 8px; margin: 16px 0 8px; }
.param-section-title { font-size: 14px; font-weight: 600; color: var(--el-text-color-primary); }
.param-section-sub { font-size: 12px; color: var(--el-text-color-secondary); }
.step-param-table { width: 100%; }

.action-bar { position: sticky; bottom: 0; display: flex; justify-content: center; gap: 10px; padding: 12px 16px; background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 4px; }
</style>
