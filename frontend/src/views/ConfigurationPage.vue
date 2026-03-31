<template>
  <div class="config-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div class="header-row">
          <div>
            <div class="section-title">系统配置</div>
            <div class="section-subtitle">管理员可修改默认模型路径、设备选择和预处理策略</div>
          </div>
          <div class="header-actions">
            <el-button @click="load">重置</el-button>
            <el-button type="primary" :loading="saving" @click="save">保存配置</el-button>
          </div>
        </div>
      </template>

      <el-form :model="config" label-width="160px">
        <el-form-item label="默认模型路径">
          <el-input v-model="config.defaultModelPath" />
        </el-form-item>

        <el-form-item label="GPU 加速">
          <el-switch v-model="config.gpuEnabled" />
        </el-form-item>

        <el-form-item label="上传上限(MB)">
          <el-input-number v-model="maxUploadMb" :min="10" :max="2048" />
        </el-form-item>

        <el-form-item label="支持格式">
          <el-select v-model="config.allowedFormats" multiple filterable allow-create default-first-option style="width: 100%" />
        </el-form-item>

        <el-divider content-position="left">预处理流水线</el-divider>

        <el-form-item label="自动白平衡">
          <el-switch v-model="config.preprocessingOptions.whiteBalance" />
        </el-form-item>

        <el-form-item label="颜色归一化">
          <el-switch v-model="config.preprocessingOptions.colorNormalization" />
        </el-form-item>

        <el-form-item label="训练增强">
          <el-switch v-model="config.preprocessingOptions.augmentation" />
        </el-form-item>

        <el-form-item label="WSI 切片">
          <el-switch v-model="config.preprocessingOptions.sliceWSI" />
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getSystemConfig, updateSystemConfig } from '@/api/system'

const config = ref({
  defaultModelPath: '',
  gpuEnabled: false,
  maxUploadSize: 1024 * 1024 * 100,
  allowedFormats: ['.svs', '.tif', '.tiff', '.png', '.jpg', '.jpeg'],
  preprocessingOptions: {
    whiteBalance: true,
    colorNormalization: true,
    augmentation: true,
    sliceWSI: true
  }
})

const saving = ref(false)

const maxUploadMb = computed({
  get: () => Math.round(config.value.maxUploadSize / 1024 / 1024),
  set: (value: number) => {
    config.value.maxUploadSize = value * 1024 * 1024
  }
})

const load = async () => {
  try {
    config.value = await getSystemConfig()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '配置加载失败')
  }
}

const save = async () => {
  saving.value = true
  try {
    await updateSystemConfig(config.value)
    ElMessage.success('配置已保存')
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '配置保存失败')
  } finally {
    saving.value = false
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
</style>
