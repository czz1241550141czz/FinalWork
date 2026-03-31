<template>
  <div class="visualization-page">
    <section class="viewer-panel glass-panel">
      <div class="viewer-header">
        <div>
          <span class="eyebrow">Visualization</span>
          <h1>分割结果可视化</h1>
          <p>预览原图、掩码叠加和分割质量指标。</p>
        </div>
        <div class="viewer-actions">
          <el-button type="primary" :loading="segmenting" @click="handleRunSegmentation">重新分割</el-button>
          <el-button @click="handleUploadNew">上传新图像</el-button>
        </div>
      </div>

      <div class="viewer-grid">
        <div class="image-stage">
          <div class="image-frame">
            <img :src="currentImageUrl" alt="原始图像" class="base-image" />
            <img :src="maskImageUrl" alt="掩码图像" class="mask-image" :style="{ opacity: maskOpacity }" />
          </div>

          <div class="control-bar">
            <span>掩码透明度</span>
            <el-slider v-model="maskOpacity" :min="0" :max="1" :step="0.01" />
            <strong>{{ Math.round(maskOpacity * 100) }}%</strong>
          </div>
        </div>

        <el-card class="meta-card">
          <div class="metric-list">
            <div class="metric-item" v-for="metric in metrics" :key="metric.label">
              <span>{{ metric.label }}</span>
              <strong>{{ metric.value }}</strong>
            </div>
          </div>

          <el-divider />

          <el-descriptions :column="1" border>
            <el-descriptions-item label="文件名">{{ imageInfo.name }}</el-descriptions-item>
            <el-descriptions-item label="处理时间">{{ processingTime }}</el-descriptions-item>
            <el-descriptions-item label="图像尺寸">{{ imageSize }}</el-descriptions-item>
            <el-descriptions-item label="模型版本">{{ modelVersion }}</el-descriptions-item>
          </el-descriptions>

          <div class="export-actions">
            <el-button type="success" @click="handleExport('pdf')">导出 PDF</el-button>
            <el-button @click="handleExport('zip')">导出 ZIP</el-button>
          </div>
        </el-card>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAppStore } from '@/stores/app'
import { exportToPdf, exportToZip, runSegmentation } from '@/api/image'

const router = useRouter()
const appStore = useAppStore()

const segmenting = ref(false)
const maskOpacity = ref(appStore.maskOpacity)

const currentImageUrl = computed(() => appStore.currentImage?.url || 'https://via.placeholder.com/720x480/e2e8f0/0f172a?text=No+Image')
const maskImageUrl = computed(() => appStore.segmentationResult?.maskUrl || 'https://via.placeholder.com/720x480/f97316/ffffff?text=Mask+Preview')

const imageInfo = computed(() => ({
  name: appStore.currentImage?.name || '暂无图像',
  format: appStore.currentImage?.type || 'image/*'
}))

const metrics = computed(() => {
  const result = appStore.segmentationResult
  return [
    { label: 'Dice', value: result?.metrics.dice?.toFixed(3) || '0.000' },
    { label: 'IoU', value: result?.metrics.iou?.toFixed(3) || '0.000' },
    { label: 'Precision', value: result?.metrics.precision?.toFixed(3) || '0.000' },
    { label: 'Recall', value: result?.metrics.recall?.toFixed(3) || '0.000' }
  ]
})

const processingTime = computed(() => appStore.segmentationResult ? '2.3 s' : '未开始')
const imageSize = computed(() => appStore.currentImage ? '512 x 512' : '--')
const modelVersion = computed(() => 'best_v1.pth')

const handleRunSegmentation = async () => {
  if (!appStore.currentImage) {
    ElMessage.warning('请先在上传页选择图像')
    return
  }

  segmenting.value = true
  try {
    const result = await runSegmentation(appStore.currentImage.id)
    appStore.setSegmentationResult(result)
    ElMessage.success('分割完成')
  } finally {
    segmenting.value = false
  }
}

const handleUploadNew = () => router.push('/upload')

const handleExport = async (format: 'pdf' | 'zip') => {
  if (!appStore.currentImage) {
    ElMessage.warning('暂无可导出的图像')
    return
  }

  if (format === 'pdf') {
    await exportToPdf(appStore.currentImage.id)
  } else {
    await exportToZip([appStore.currentImage.id])
  }

  ElMessage.success(`已触发 ${format.toUpperCase()} 导出`)
}
</script>

<style scoped>
.visualization-page {
  display: grid;
}

.viewer-panel {
  padding: 28px;
  border-radius: 30px;
}

.viewer-header {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 24px;
}

.eyebrow {
  display: inline-flex;
  padding: 8px 12px;
  border-radius: 999px;
  margin-bottom: 14px;
  background: rgba(29, 78, 216, 0.1);
  color: #1d4ed8;
  font-size: 12px;
  font-weight: 700;
}

.viewer-header h1 {
  font-size: 34px;
  color: #0f172a;
}

.viewer-header p {
  margin-top: 10px;
  color: #64748b;
}

.viewer-actions {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.viewer-grid {
  display: grid;
  grid-template-columns: 1.3fr 0.7fr;
  gap: 22px;
}

.image-stage,
.meta-card {
  border-radius: 26px;
}

.image-frame {
  position: relative;
  min-height: 500px;
  overflow: hidden;
  border-radius: 28px;
  background: #e2e8f0;
}

.base-image,
.mask-image {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.control-bar {
  margin-top: 16px;
  display: grid;
  grid-template-columns: 100px 1fr 60px;
  gap: 14px;
  align-items: center;
}

.metric-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.metric-item {
  padding: 16px;
  border-radius: 20px;
  background: rgba(248, 250, 252, 0.95);
}

.metric-item span {
  display: block;
  color: #64748b;
  font-size: 12px;
}

.metric-item strong {
  display: block;
  margin-top: 8px;
  font-size: 24px;
  color: #0f172a;
}

.export-actions {
  margin-top: 20px;
  display: flex;
  gap: 10px;
}

@media (max-width: 980px) {
  .viewer-header,
  .viewer-grid {
    grid-template-columns: 1fr;
    flex-direction: column;
  }
}
</style>
