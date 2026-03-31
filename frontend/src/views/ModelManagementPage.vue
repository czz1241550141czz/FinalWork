<template>
  <div class="model-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div class="header-row">
          <div>
            <div class="section-title">模型管理</div>
            <div class="section-subtitle">管理员可切换当前生效模型权重</div>
          </div>
          <el-button type="primary" @click="load">刷新列表</el-button>
        </div>
      </template>

      <el-table :data="models" v-loading="loading">
        <el-table-column prop="name" label="模型名称" />
        <el-table-column prop="version" label="版本" width="120" />
        <el-table-column prop="accuracy" label="准确率" width="140">
          <template #default="{ row }">{{ (row.accuracy * 100).toFixed(1) }}%</template>
        </el-table-column>
        <el-table-column prop="size" label="大小" width="120" />
        <el-table-column prop="createdAt" label="创建时间" width="140" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.active ? 'success' : 'info'">{{ row.active ? '当前生效' : '可切换' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button size="small" :disabled="row.active || switching" @click="handleSwitch(row.id)">切换</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getModels, switchModel } from '@/api/model'

const models = ref<any[]>([])
const loading = ref(false)
const switching = ref(false)

const load = async () => {
  loading.value = true
  try {
    models.value = await getModels()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '加载模型失败')
  } finally {
    loading.value = false
  }
}

const handleSwitch = async (modelId: string) => {
  switching.value = true
  try {
    await switchModel(modelId)
    ElMessage.success('模型切换成功')
    await load()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '模型切换失败')
  } finally {
    switching.value = false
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
}
</style>
