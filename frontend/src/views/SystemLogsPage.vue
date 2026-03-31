<template>
  <div class="logs-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div class="header-row">
          <div>
            <div class="section-title">系统日志</div>
            <div class="section-subtitle">管理员可查看系统运行轨迹并清理缓存</div>
          </div>
          <div class="header-actions">
            <el-button @click="load">刷新</el-button>
            <el-button type="danger" :loading="clearing" @click="handleClearCache">清空缓存</el-button>
          </div>
        </div>
      </template>

      <el-table :data="logs" v-loading="loading">
        <el-table-column prop="timestamp" label="时间" width="180" />
        <el-table-column prop="level" label="级别" width="100" />
        <el-table-column prop="module" label="模块" width="120" />
        <el-table-column prop="user" label="用户" width="120" />
        <el-table-column prop="message" label="内容" />
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          background
          layout="prev, pager, next"
          :total="total"
          :page-size="limit"
          :current-page="page"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { clearCache, getSystemLogs } from '@/api/system'

const logs = ref<any[]>([])
const loading = ref(false)
const clearing = ref(false)
const page = ref(1)
const limit = ref(20)
const total = ref(0)

const load = async () => {
  loading.value = true
  try {
    const response = await getSystemLogs(page.value, limit.value)
    logs.value = response.logs
    total.value = response.total
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '日志加载失败')
  } finally {
    loading.value = false
  }
}

const handlePageChange = async (value: number) => {
  page.value = value
  await load()
}

const handleClearCache = async () => {
  try {
    await ElMessageBox.confirm('确认清空缓存目录吗？此操作不会删除已上传原图。', '提示', {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'warning'
    })

    clearing.value = true
    await clearCache()
    ElMessage.success('缓存已清空')
    await load()
  } catch {
    return
  } finally {
    clearing.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-card {
  border-radius: 30px;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
