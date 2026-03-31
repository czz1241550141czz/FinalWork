<template>
  <div class="model-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div>
          <div class="section-title">模型管理</div>
          <div class="section-subtitle">查看当前模型与备选版本</div>
        </div>
      </template>

      <el-table :data="models">
        <el-table-column prop="name" label="模型名称" />
        <el-table-column prop="version" label="版本" width="120" />
        <el-table-column prop="accuracy" label="准确率" width="160">
          <template #default="{ row }">
            {{ (row.accuracy * 100).toFixed(1) }}%
          </template>
        </el-table-column>
        <el-table-column prop="size" label="大小" width="140" />
        <el-table-column prop="createdAt" label="创建时间" width="160" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getModels } from '@/api/model'

const models = ref<any[]>([])

onMounted(async () => {
  models.value = await getModels()
})
</script>

<style scoped>
.page-card {
  border-radius: 30px;
}
</style>
