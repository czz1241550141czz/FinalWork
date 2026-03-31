<template>
  <div class="logs-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div>
          <div class="section-title">系统日志</div>
          <div class="section-subtitle">展示最近的系统运行记录</div>
        </div>
      </template>

      <el-table :data="logs" v-loading="loading">
        <el-table-column prop="timestamp" label="时间" width="200" />
        <el-table-column prop="level" label="级别" width="120" />
        <el-table-column prop="module" label="模块" width="140" />
        <el-table-column prop="message" label="内容" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getSystemLogs } from '@/api/system'

const logs = ref<any[]>([])
const loading = ref(false)

onMounted(async () => {
  loading.value = true
  try {
    const response = await getSystemLogs()
    logs.value = response.logs
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.page-card {
  border-radius: 30px;
}
</style>
