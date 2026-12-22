<template>
  <div class="app-container">
    <el-card shadow="never" class="autotest-placeholder">
      <div class="placeholder-header">
        <span class="placeholder-title">场景管理</span>
        <el-tag size="small" type="info">路由占位</el-tag>
      </div>
      <el-empty description="场景管理模块建设中" />
    </el-card>
  </div>
</template>

<script setup name="AutoTestScenario"></script>

<style scoped>
.autotest-placeholder { min-height: calc(100vh - 120px); }
.placeholder-header { display: flex; align-items: center; gap: 8px; }
.placeholder-title { font-size: 16px; font-weight: 600; }
</style>
