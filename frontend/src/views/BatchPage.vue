<template>
  <div class="batch-page">
    <section class="batch-panel glass-panel">
      <div class="batch-header">
        <div>
          <span class="eyebrow">Batch Processing</span>
          <h1>批量处理任务</h1>
          <p>演示批量分割进度、指标汇总与结果导出。</p>
        </div>
        <div class="batch-actions">
          <el-button type="primary" :loading="processing" @click="handleStartBatch">开始处理</el-button>
          <el-button @click="handleSeedImages">生成示例任务</el-button>
        </div>
      </div>

      <div class="stats-row">
        <el-statistic title="已选图像" :value="selectedImages.length" />
        <el-statistic title="已完成" :value="processedCount" />
        <el-statistic title="处理进度" :value="progressPercentage">
          <template #suffix>%</template>
        </el-statistic>
        <el-statistic title="平均 Dice" :value="averageDice" :precision="3" />
      </div>

      <el-progress :percentage="progressPercentage" :stroke-width="12" striped striped-flow />

      <div v-if="batchResults.length > 0" class="result-grid">
        <el-card v-for="result in batchResults" :key="result.id" class="result-card">
          <div class="result-thumb"></div>
          <strong>{{ result.imageName }}</strong>
          <p>Dice: {{ result.metrics.dice.toFixed(3) }}</p>
          <p>IoU: {{ result.metrics.iou.toFixed(3) }}</p>
        </el-card>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'

const selectedImages = ref<any[]>([])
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

const handleSeedImages = () => {
  selectedImages.value = Array.from({ length: 6 }, (_, index) => ({
    id: `image-${index + 1}`,
    name: `patient_${String(index + 1).padStart(3, '0')}.svs`
  }))
  processedCount.value = 0
  batchResults.value = []
  ElMessage.success('已生成示例批量任务')
}

const handleStartBatch = async () => {
  if (selectedImages.value.length === 0) {
    handleSeedImages()
  }

  processing.value = true
  batchResults.value = []

  for (let index = 0; index < selectedImages.value.length; index += 1) {
    await new Promise(resolve => setTimeout(resolve, 280))
    processedCount.value = index + 1
    batchResults.value.push({
      id: selectedImages.value[index].id,
      imageName: selectedImages.value[index].name,
      metrics: {
        dice: 0.84 + Math.random() * 0.1,
        iou: 0.8 + Math.random() * 0.08
      }
    })
  }

  processing.value = false
  ElMessage.success('批量处理完成')
}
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
  height: 140px;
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
