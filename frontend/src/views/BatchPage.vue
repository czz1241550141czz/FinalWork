<template>
  <div class="batch-page">
    <section class="batch-panel glass-panel">
      <div class="batch-header">
        <div>
          <span class="eyebrow">Batch Processing</span>
          <h1>批量处理任务</h1>
          <p>批量执行分割，展示缩略图网格，并支持对历史样本逐个管理。</p>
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

      <el-card class="sample-table-card">
        <template #header>
          <div class="card-head">
            <span>历史样本列表</span>
            <span class="table-tip">显示之前上传的全部样本，并支持按样本单独删除。</span>
          </div>
        </template>

        <el-table :data="selectedImages" empty-text="暂无样本" stripe>
          <el-table-column prop="name" label="样本名称" min-width="220" show-overflow-tooltip />
          <el-table-column label="来源" min-width="120">
            <template #default="{ row }">{{ row.sourceType || '--' }}</template>
          </el-table-column>
          <el-table-column label="分割状态" min-width="120">
            <template #default="{ row }">
              <el-tag :type="row.metricsAvailable ? 'success' : row.overlayUrl || row.predMaskUrl ? 'warning' : 'info'">
                {{ row.metricsAvailable ? '有指标' : row.overlayUrl || row.predMaskUrl ? '仅预测结果' : '未分割' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Dice" min-width="100">
            <template #default="{ row }">{{ row.metricsAvailable && row.lastMetrics ? row.lastMetrics.dice.toFixed(3) : '--' }}</template>
          </el-table-column>
          <el-table-column label="IoU" min-width="100">
            <template #default="{ row }">{{ row.metricsAvailable && row.lastMetrics ? row.lastMetrics.iou.toFixed(3) : '--' }}</template>
          </el-table-column>
          <el-table-column label="上传时间" min-width="180">
            <template #default="{ row }">{{ row.createdAt ? new Date(row.createdAt).toLocaleString() : '--' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button type="danger" link @click="handleDeleteSample(row.id, row.name)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <div v-if="batchResults.length > 0" class="result-grid">
        <el-card v-for="result in batchResults" :key="result.id" class="result-card">
          <img class="result-thumb" :src="result.overlayUrl || result.maskUrl || result.baseUrl" alt="result" />
          <strong>{{ result.imageName }}</strong>
          <p>Dice: {{ result.metrics.dice.toFixed(3) }}</p>
          <p>IoU: {{ result.metrics.iou.toFixed(3) }}</p>
          <p>Precision: {{ result.metrics.precision.toFixed(3) }}</p>
          <p>Recall: {{ result.metrics.recall.toFixed(3) }}</p>
        </el-card>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { deleteImage, exportToZip, listImages, runBatchSegmentation, type UploadedImage } from '@/api/image'

const selectedImages = ref<UploadedImage[]>([])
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
    selectedImages.value = response.images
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
    await loadImages()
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

const handleDeleteSample = (imageId: string, imageName: string) => {
  ElMessageBox.confirm(`确认删除样本“${imageName}”吗？该样本及其历史分割结果会一起移除。`, '删除样本', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning'
  })
    .then(async () => {
      await deleteImage(imageId)
      selectedImages.value = selectedImages.value.filter((item) => item.id !== imageId)
      batchResults.value = batchResults.value.filter((item) => item.id !== imageId)
      processedCount.value = batchResults.value.length
      ElMessage.success('样本已删除')
    })
    .catch(() => undefined)
}

onMounted(loadImages)
</script>

<style scoped>
.batch-page {
  display: grid;
}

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
  flex-wrap: wrap;
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 18px;
}

.sample-table-card {
  margin-top: 22px;
  border-radius: 24px;
}

.card-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.table-tip {
  color: #64748b;
  font-size: 13px;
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
