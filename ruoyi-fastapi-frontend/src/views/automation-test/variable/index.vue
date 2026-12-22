<template>
  <div class="app-container variable-page">
    <div class="variable-layout">
      <aside class="tree-panel">
        <div class="tree-header">
          <span class="panel-title">变量目录</span>
          <el-button link type="primary" icon="Plus" v-hasPermi="['autotest:variable:add']" @click="openAddNode">新增目录</el-button>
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
          class="variable-tree"
          @node-click="handleNodeClick"
        >
          <template #default="{ data }">
            <span class="tree-node">
              <span class="tree-node-label">
                <el-icon><Folder /></el-icon>
                <span class="tree-name">{{ data.name }}</span>
              </span>
              <span class="tree-node-right">
                <el-button link type="primary" size="small" icon="Edit" title="重命名" v-hasPermi="['autotest:variable:edit']" @click.stop="openEditNode(data)" />
                <el-button link type="danger" size="small" icon="Delete" title="删除目录" v-hasPermi="['autotest:variable:remove']" @click.stop="handleDeleteNode(data)" />
                <el-tag size="small" type="info" round>{{ data.count }}</el-tag>
              </span>
            </span>
          </template>
        </el-tree>
      </aside>

      <section class="content-panel">
        <el-form :inline="true" :model="query" class="query-form">
          <el-form-item label="变量名称">
            <el-input v-model="query.varName" clearable placeholder="请输入变量名称" @keyup.enter="handleQuery" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" icon="Search" @click="handleQuery">查询</el-button>
            <el-button icon="Refresh" @click="resetQuery">重置</el-button>
          </el-form-item>
        </el-form>

        <div class="toolbar">
          <el-button type="primary" icon="Plus" v-hasPermi="['autotest:variable:add']" @click="openAddVariable">新增</el-button>
          <el-button type="danger" plain icon="Delete" v-hasPermi="['autotest:variable:remove']" :disabled="!selectedIds.length" @click="handleBatchDelete">删除</el-button>
          <span v-if="selectedIds.length" class="selected-tip">已选 {{ selectedIds.length }} 项</span>
          <el-button class="refresh-btn" link icon="Refresh" title="刷新" @click="refreshData" />
        </div>

        <el-table
          ref="tableRef"
          v-loading="loading"
          :data="rows"
          border
          class="variable-table"
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="50" align="center" />
          <el-table-column type="index" label="序号" width="70" align="center" :index="indexMethod" />
          <el-table-column prop="varName" label="变量名" min-width="150" show-overflow-tooltip>
            <template #default="{ row }">
              <el-button link type="primary" @click="openEdit(row)">{{ row.varName }}</el-button>
            </template>
          </el-table-column>
          <el-table-column prop="varValue" label="变量值" min-width="220" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="value-cell">
                <span class="value-text">{{ row.varValue }}</span>
                <el-button link size="small" icon="CopyDocument" title="复制变量值" @click.stop="copyValue(row)" />
              </span>
            </template>
          </el-table-column>
          <el-table-column label="变量类型" width="100" align="center">
            <template #default="{ row }"><el-tag size="small" type="info">{{ row.varType || 'String' }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="varPath" label="变量层级" min-width="220" show-overflow-tooltip />
          <el-table-column prop="createBy" label="创建人" width="120" show-overflow-tooltip />
          <el-table-column prop="updateTime" label="更新时间" width="170" align="center">
            <template #default="{ row }">{{ formatTime(row.updateTime) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="140" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link type="primary" v-hasPermi="['autotest:variable:edit']" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" v-hasPermi="['autotest:variable:remove']" @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="variableDialogVisible" :title="variableForm.varId ? '编辑变量' : '新建变量'" width="700px" destroy-on-close>
      <el-form ref="variableFormRef" :model="variableForm" :rules="variableRules" label-width="90px">
        <el-form-item label="变量名" prop="varName">
          <el-input v-model="variableForm.varName" maxlength="500" placeholder="请输入" />
        </el-form-item>
        <el-form-item label="变量值" prop="varValue">
          <el-input v-model="variableForm.varValue" type="textarea" :rows="3" placeholder="请输入" />
        </el-form-item>
        <el-form-item label="变量类型">
          <el-select v-model="variableForm.varType" style="width: 200px">
            <el-option v-for="item in varTypeOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="变量层级">
          <el-input :model-value="variableFormPath" readonly />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="variableForm.varDesc" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="请输入描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="variableDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveVariable">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="treeDialogVisible" :title="treeForm.id ? '重命名目录' : '新增目录'" width="460px" destroy-on-close>
      <el-form ref="treeFormRef" :model="treeForm" :rules="treeRules" label-width="90px">
        <el-form-item v-if="!treeForm.id" label="上级目录">
          <el-tree-select
            v-model="treeForm.parentId"
            :data="treeData"
            :props="{ label: 'name', children: 'children' }"
            node-key="id"
            check-strictly
            default-expand-all
            clearable
            :render-after-expand="false"
            placeholder="不选则为根目录"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="目录名称" prop="name">
          <el-input v-model="treeForm.name" maxlength="500" placeholder="请输入目录名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="treeDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="treeSaving" @click="saveTreeNode">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup name="AutoTestVariable">
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { Folder, Search } from '@element-plus/icons-vue'
import {
  addVariable,
  addVariableTree,
  delVariableTree,
  delVariables,
  getVariable,
  listVariableTree,
  listVariables,
  updateVariable,
  updateVariableTree
} from '@/api/autotest/variable'

const { proxy } = getCurrentInstance()
const varTypeOptions = ['String', 'Int', 'Long', 'Decimal', 'Boolean', 'JSON', 'Number', 'Date', 'DateTime']

const treeRef = ref()
const tableRef = ref()
const variableFormRef = ref()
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
const query = reactive({ pageNum: 1, pageSize: 15, varName: undefined, varNode: undefined })

const variableDialogVisible = ref(false)
const variableForm = reactive({ varId: undefined, varName: '', varValue: '', varDesc: '', varType: 'String', varNode: '', projectId: undefined })
const variableRules = {
  varName: [{ required: true, message: '变量名不能为空', trigger: 'blur' }],
  varValue: [{ required: true, message: '变量值不能为空', trigger: 'blur' }]
}
const treeDialogVisible = ref(false)
const treeForm = reactive({ id: undefined, parentId: undefined, name: '', projectId: undefined })
const treeRules = {
  name: [{ required: true, message: '目录名称不能为空', trigger: 'blur' }]
}

const variableFormPath = computed(() => findNodePath(treeData.value, variableForm.varNode) || findNodePath(treeData.value, selectedNodeId.value))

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
  if (!value) return true
  return (data.name || '').toLowerCase().includes(value.toLowerCase())
}

watch(treeKeyword, value => treeRef.value?.filter(value))

function formatTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 19)
}

function indexMethod(index) {
  return (query.pageNum - 1) * query.pageSize + index + 1
}

function loadTree() {
  treeLoading.value = true
  listVariableTree()
    .then(res => {
      treeData.value = res.data || []
      if (!selectedNodeId.value || !findNode(treeData.value, selectedNodeId.value)) {
        selectedNodeId.value = treeData.value[0]?.id || ''
        query.varNode = selectedNodeId.value || undefined
        query.pageNum = 1
        load()
      }
      nextTick(() => treeRef.value?.setCurrentKey(selectedNodeId.value || null))
    })
    .finally(() => {
      treeLoading.value = false
    })
}

function handleNodeClick(data) {
  selectedNodeId.value = data.id
  query.varNode = data.id
  query.pageNum = 1
  load()
}

function load() {
  loading.value = true
  listVariables(query)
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
  query.varName = undefined
  query.pageNum = 1
  load()
}

function refreshData() {
  loadTree()
  load()
}

function handleSelectionChange(selection) {
  selectedRows.value = selection
  selectedIds.value = selection.map(item => item.varId)
}

function openAddVariable() {
  if (!selectedNodeId.value) {
    proxy.$modal.msgWarning('请先选择左侧变量目录')
    return
  }
  Object.assign(variableForm, {
    varId: undefined,
    varName: '',
    varValue: '',
    varDesc: '',
    varType: 'String',
    varNode: selectedNodeId.value,
    projectId: undefined
  })
  variableDialogVisible.value = true
  nextTick(() => variableFormRef.value?.clearValidate())
}

function openEdit(row) {
  getVariable(row.varId).then(res => {
    const detail = res.data || {}
    Object.assign(variableForm, {
      varId: detail.varId,
      varName: detail.varName || '',
      varValue: detail.varValue || '',
      varDesc: detail.varDesc || '',
      varType: detail.varType || 'String',
      varNode: detail.varNode,
      projectId: detail.projectId
    })
    variableDialogVisible.value = true
    nextTick(() => variableFormRef.value?.clearValidate())
  })
}

function saveVariable() {
  variableFormRef.value.validate(valid => {
    if (!valid) return
    saving.value = true
    const request = variableForm.varId ? updateVariable : addVariable
    request({ ...variableForm })
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        variableDialogVisible.value = false
        loadTree()
        load()
      })
      .finally(() => {
        saving.value = false
      })
  })
}

function handleDelete(row) {
  proxy.$modal.confirm(`确认删除变量“${row.varName}”吗？`).then(() => delVariables(row.varId)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    loadTree()
    load()
  })
}

function handleBatchDelete() {
  if (!selectedIds.value.length) return
  proxy.$modal.confirm(`确认删除选中的 ${selectedIds.value.length} 个变量吗？`).then(() => delVariables(selectedIds.value.join(','))).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    loadTree()
    load()
  })
}

function copyValue(row) {
  if (navigator.clipboard?.writeText) {
    navigator.clipboard.writeText(row.varValue || '').then(() => proxy.$modal.msgSuccess('已复制变量值'))
  } else {
    proxy.$modal.msgWarning('当前环境不支持剪贴板')
  }
}

function openAddNode() {
  Object.assign(treeForm, {
    id: undefined,
    parentId: selectedNodeId.value || undefined,
    name: '',
    projectId: undefined
  })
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
    const request = treeForm.id ? updateVariableTree : addVariableTree
    request({ ...treeForm })
      .then(() => {
        proxy.$modal.msgSuccess('保存成功')
        treeDialogVisible.value = false
        loadTree()
      })
      .finally(() => {
        treeSaving.value = false
      })
  })
}

function handleDeleteNode(data) {
  proxy.$modal.confirm(`确认删除目录“${data.name}”吗？目录下存在子目录或变量时无法删除。`).then(() => delVariableTree(data.id)).then(() => {
    proxy.$modal.msgSuccess('删除成功')
    if (selectedNodeId.value === data.id) {
      selectedNodeId.value = ''
      query.varNode = undefined
    }
    loadTree()
  })
}

loadTree()
</script>

<style scoped>
.variable-page { padding: 16px; }
.variable-layout { display: flex; gap: 16px; min-height: calc(100vh - 110px); }
.tree-panel { width: 270px; flex-shrink: 0; border: 1px solid var(--el-border-color-lighter); border-radius: 4px; padding: 12px; display: flex; flex-direction: column; background: var(--el-bg-color); }
.tree-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.panel-title { font-size: 15px; font-weight: 600; }
.tree-search { margin-bottom: 10px; }
.variable-tree { flex: 1; overflow: auto; min-height: 240px; }
.tree-node { flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 6px; overflow: hidden; }
.tree-node-label { display: flex; align-items: center; gap: 5px; min-width: 0; }
.tree-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-right { display: flex; align-items: center; gap: 2px; opacity: 0; transition: opacity 0.15s; }
.tree-node:hover .tree-node-right, .el-tree-node.is-current .tree-node-right { opacity: 1; }
.content-panel { flex: 1; min-width: 0; }
.query-form { margin-bottom: 4px; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.selected-tip { color: var(--el-text-color-secondary); font-size: 13px; }
.refresh-btn { margin-left: auto; }
.variable-table { width: 100%; }
.value-cell { display: flex; align-items: center; gap: 4px; min-width: 0; }
.value-text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
