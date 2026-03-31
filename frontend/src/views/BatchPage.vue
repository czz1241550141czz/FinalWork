<template>
  <div class="batch-page">
    <section class="batch-panel glass-panel">
      <div class="batch-header">
        <div>
          <span class="eyebrow">Batch Processing</span>
          <h1>批量处理任务</h1>
          <p>批量执行分割，展示缩略图网格，并导出 ZIP 结果包。</p>
        </div>
        <div class="batch-actions">
          <el-button @click="loadImages">刷新样本</el-button>
          <el-button type="primary" :loading="processing" @click="handleStartBatch">开始处理</el-button>
          <el-button type="success" :disabled="batchResults.length === 0" @click="handleExportZip">导出 ZIP</el-button>
        </div>
      </div>

      <div class="stats-row">
        <el-statistic title="样本总数" :value="selectedImages.length" />
        <el-statistic title="已完成" :value="processedCount" />
        <el-statistic title="处理进度" :value="progressPercentage">
          <template #suffix>%</template>
        </el-statistic>
        <el-statistic title="平均 Dice" :value="averageDice" :precision="3" />
      </div>

      <el-progress :percentage="progressPercentage" :stroke-width="12" striped striped-flow />

      <div v-if="batchResults.length > 0" class="result-grid">
        <el-card v-for="result in batchResults" :key="result.id" class="result-card">
          <img class="result-thumb" :src="result.overlayUrl || result.maskUrl || result.baseUrl" alt="result" />
          <strong>{{ result.imageName }}</strong>
          <p>Dice: {{ result.metrics.dice.toFixed(3) }}</p>
          <p>IoU: {{ result.metrics.iou.toFixed(3) }}</p>
        </el-card>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { exportToZip, listImages, runBatchSegmentation } from '@/api/image'

const selectedImages = ref<Array<{ id: string; name: string; url: string }>>([])
const batchResults = ref<any[]>([])
const processing = ref(false)
const processedCount = ref(0)

const progressPercentage = computed(() => {
  if (selectedImages.value.length === 0) return 0
  return Math.round((processedCount.value / selectedImages.value.length) * 100)
})

const averageDice = computed(() => {
  if (batchResults.value.length === 0) return 0
  return batchResults.value.reduce((sum, item) => sum + item.metrics.dice, 0) / batchResults.value.length
})

const loadImages = async () => {
  try {
    const response = await listImages()
    selectedImages.value = response.images.map((x) => ({ id: x.id, name: x.name, url: x.url }))
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '加载样本失败')
  }
}

const handleStartBatch = async () => {
  if (selectedImages.value.length === 0) {
    await loadImages()
    if (selectedImages.value.length === 0) {
      ElMessage.warning('暂无可处理样本，请先上传图像')
      return
    }
  }

  processing.value = true
  batchResults.value = []
  processedCount.value = 0

  try {
    const ids = selectedImages.value.map((item) => item.id)
    const results = await runBatchSegmentation(ids)

    batchResults.value = results.map((result, idx) => ({
      id: result.imageId,
      imageName: selectedImages.value[idx]?.name || result.imageId,
      baseUrl: selectedImages.value[idx]?.url,
      maskUrl: result.maskUrl,
      overlayUrl: result.overlayUrl,
      metrics: result.metrics
    }))

    processedCount.value = results.length
    ElMessage.success('批量处理完成')
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '批量处理失败')
  } finally {
    processing.value = false
  }
}

const handleExportZip = async () => {
  try {
    const imageIds = batchResults.value.map((x) => x.id)
    const result = await exportToZip(imageIds)
    window.open(result.url, '_blank')
    ElMessage.success('ZIP 导出已生成')
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '导出失败')
  }
}

onMounted(loadImages)
</script>

<style scoped>
.batch-panel {
  padding: 28px;
  border-radius: 30px;
}

.batch-header {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 22px;
}

.eyebrow {
  display: inline-flex;
  padding: 8px 12px;
  border-radius: 999px;
  margin-bottom: 14px;
  background: rgba(22, 163, 74, 0.1);
  color: #15803d;
  font-size: 12px;
  font-weight: 700;
}

.batch-header h1 {
  font-size: 34px;
}

.batch-header p {
  margin-top: 8px;
  color: #64748b;
}

.batch-actions {
  display: flex;
  gap: 10px;
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 18px;
}

.result-grid {
  margin-top: 24px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.result-thumb {
  width: 100%;
  height: 140px;
  object-fit: cover;
  border-radius: 18px;
  margin-bottom: 14px;
  background: linear-gradient(135deg, #cbd5e1, #e2e8f0);
}

.result-card strong {
  display: block;
  margin-bottom: 8px;
}

.result-card p {
  color: #64748b;
}

@media (max-width: 980px) {
  .batch-header,
  .stats-row,
  .result-grid {
    grid-template-columns: 1fr;
    flex-direction: column;
  }
}
</style>
