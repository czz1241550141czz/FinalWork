<template>
  <div class="config-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div>
          <div class="section-title">系统配置</div>
          <div class="section-subtitle">查看当前模型路径、上传限制和预处理策略</div>
        </div>
      </template>

      <el-descriptions :column="1" border>
        <el-descriptions-item label="默认模型路径">{{ config.defaultModelPath }}</el-descriptions-item>
        <el-descriptions-item label="GPU 加速">{{ config.gpuEnabled ? '开启' : '关闭' }}</el-descriptions-item>
        <el-descriptions-item label="上传上限">{{ formatSize(config.maxUploadSize) }}</el-descriptions-item>
        <el-descriptions-item label="支持格式">{{ config.allowedFormats.join(', ') }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getSystemConfig } from '@/api/system'

const config = ref({
  defaultModelPath: '',
  gpuEnabled: false,
  maxUploadSize: 0,
  allowedFormats: [] as string[]
})

onMounted(async () => {
  config.value = await getSystemConfig()
})

const formatSize = (size: number) => `${Math.round(size / 1024 / 1024)} MB`
</script>

<style scoped>
.page-card {
  border-radius: 30px;
}
</style>
