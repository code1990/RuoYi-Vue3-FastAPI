<template>
  <div class="app-container">
    <el-card shadow="never" class="autotest-placeholder">
      <div class="placeholder-header">
        <span class="placeholder-title">配置管理</span>
        <el-tag size="small" type="info">路由占位</el-tag>
      </div>
      <el-empty description="配置管理模块建设中" />
    </el-card>
  </div>
</template>

<script setup name="AutoTestConfig"></script>

<style scoped>
.autotest-placeholder { min-height: calc(100vh - 120px); }
.placeholder-header { display: flex; align-items: center; gap: 8px; }
.placeholder-title { font-size: 16px; font-weight: 600; }
</style>
