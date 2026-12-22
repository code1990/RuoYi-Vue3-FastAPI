<template>
  <div class="app-container case-page">
    <el-tabs v-model="activeTab" class="page-tabs">
      <el-tab-pane label="自动化用例" name="case">
        <CaseList v-if="activeTab === 'case'" />
      </el-tab-pane>
      <el-tab-pane label="执行集" name="set">
        <ExecSetList v-if="activeTab === 'set'" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup name="AutoTestCase">
import { ref } from 'vue'
import CaseList from './components/CaseList.vue'
import ExecSetList from './components/ExecSetList.vue'

const activeTab = ref('case')
</script>

<style scoped>
.case-page { padding: 16px; }
.page-tabs { margin-top: -8px; }
</style>
