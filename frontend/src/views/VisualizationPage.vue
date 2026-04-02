<template>
  <div class="visualization-page">
    <section class="viewer-panel glass-panel">
      <div class="viewer-header">
        <div>
          <span class="eyebrow">Visualization</span>
          <h1>分割结果可视化</h1>
          <p>原图与分割叠加图对比，可调掩码透明度并展示指标。</p>
        </div>
        <div class="viewer-actions">
          <el-select
            v-model="selectedImageId"
            class="image-selector"
            placeholder="选择历史样本"
            filterable
            clearable
            @change="handleSelectImage"
          >
            <el-option v-for="item in availableImages" :key="item.id" :label="item.name" :value="item.id" />
          </el-select>
          <el-button type="primary" :loading="segmenting" @click="handleRunSegmentation">重新分割</el-button>
          <el-button @click="handleUploadNew">上传新图像</el-button>
        </div>
      </div>

      <div class="viewer-grid">
        <div class="image-stage">
          <div class="image-frame">
            <img :src="currentImageUrl" alt="原始图像" class="base-image" />
            <img :src="overlayImageUrl" alt="叠加图" class="mask-image" :style="{ opacity: maskOpacity }" />
          </div>

          <div class="control-bar">
            <span>叠加透明度</span>
            <el-slider v-model="maskOpacity" :min="0" :max="1" :step="0.01" />
            <strong>{{ Math.round(maskOpacity * 100) }}%</strong>
          </div>
        </div>

        <el-card class="meta-card">
          <el-alert
            v-if="!metricsAvailable"
            class="metric-alert"
            type="warning"
            :closable="false"
            title="当前样本未绑定真值掩码，无法计算 Dice、IoU、Precision、Recall。"
          />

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
            <el-descriptions-item label="分割状态">{{ segmentationStatus }}</el-descriptions-item>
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
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAppStore, type ImageItem } from '@/stores/app'
import { exportToPdf, exportToZip, listImages, runSegmentation, type UploadedImage } from '@/api/image'

const router = useRouter()
const appStore = useAppStore()

const segmenting = ref(false)
const maskOpacity = ref(appStore.maskOpacity)
const availableImages = ref<UploadedImage[]>([])
const selectedImageId = ref('')

watch(maskOpacity, (value) => {
  appStore.setMaskOpacity(value)
})

const currentImageUrl = computed(() => appStore.currentImage?.url || 'https://via.placeholder.com/720x480/e2e8f0/0f172a?text=No+Image')
const overlayImageUrl = computed(
  () =>
    appStore.segmentationResult?.overlayUrl ||
    appStore.currentImage?.overlayUrl ||
    appStore.segmentationResult?.maskUrl ||
    appStore.currentImage?.predMaskUrl ||
    currentImageUrl.value
)

const imageInfo = computed(() => ({
  name: appStore.currentImage?.name || '暂无图像',
  format: appStore.currentImage?.type || 'image/*'
}))

const metrics = computed(() => {
  const result = appStore.segmentationResult?.metrics || appStore.currentImage?.lastMetrics
  return [
    { label: 'Dice', value: result?.dice?.toFixed(3) || '--' },
    { label: 'IoU', value: result?.iou?.toFixed(3) || '--' },
    { label: 'Precision', value: result?.precision?.toFixed(3) || '--' },
    { label: 'Recall', value: result?.recall?.toFixed(3) || '--' }
  ]
})

const metricsAvailable = computed(() => {
  if (typeof appStore.segmentationResult?.metricsAvailable === 'boolean') {
    return appStore.segmentationResult.metricsAvailable
  }
  return Boolean(appStore.currentImage?.metricsAvailable)
})

const processingTime = computed(() => {
  if (appStore.segmentationResult?.timestamp) {
    return appStore.segmentationResult.timestamp.toLocaleString()
  }
  return appStore.currentImage?.lastSegmentedAt ? new Date(appStore.currentImage.lastSegmentedAt).toLocaleString() : '未开始'
})

const imageSize = computed(() => (appStore.currentImage ? `${(appStore.currentImage.size / 1024 / 1024).toFixed(2)} MB` : '--'))
const modelVersion = computed(() => appStore.segmentationResult?.backend || 'unet')
const segmentationStatus = computed(() =>
  appStore.segmentationResult || appStore.currentImage?.lastMetrics ? '已生成结果' : '未分割'
)

const toImageItem = (image: UploadedImage): ImageItem => ({
  id: image.id,
  name: image.name,
  url: image.url,
  size: image.size,
  type: image.type || 'image/*',
  uploadTime: image.createdAt ? new Date(image.createdAt) : new Date(),
  predMaskUrl: image.predMaskUrl,
  overlayUrl: image.overlayUrl,
  lastMetrics: image.lastMetrics || null,
  metricsAvailable: image.metricsAvailable ?? Boolean(image.lastMetrics),
  lastSegmentedAt: image.lastSegmentedAt || null
})

const syncSelectedValue = () => {
  selectedImageId.value = appStore.currentImage?.id || ''
}

const loadAvailableImages = async () => {
  try {
    const response = await listImages()
    availableImages.value = response.images
    if (!appStore.currentImage && availableImages.value.length > 0) {
      appStore.setCurrentImage(toImageItem(availableImages.value[0]))
    } else if (appStore.currentImage) {
      const fresh = availableImages.value.find((item) => item.id === appStore.currentImage?.id)
      if (fresh) {
        appStore.setCurrentImage(toImageItem(fresh))
      }
    }
    syncSelectedValue()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '加载样本失败')
  }
}

const handleSelectImage = (imageId: string) => {
  const image = availableImages.value.find((item) => item.id === imageId)
  if (!image) return
  appStore.setCurrentImage(toImageItem(image))
  appStore.clearSegmentationResult()
}

const handleRunSegmentation = async () => {
  if (!appStore.currentImage) {
    ElMessage.warning('请先在上传页选择图像')
    return
  }

  segmenting.value = true
  try {
    const result = await runSegmentation(appStore.currentImage.id)
    appStore.setSegmentationResult(result)
    const current = availableImages.value.find((item) => item.id === appStore.currentImage?.id)
    if (current) {
      current.predMaskUrl = result.maskUrl
      current.overlayUrl = result.overlayUrl
      current.lastMetrics = result.metrics
      current.metricsAvailable = result.metricsAvailable
      current.lastSegmentedAt = result.timestamp.toISOString()
      appStore.setCurrentImage(toImageItem(current))
    }
    ElMessage.success('分割完成')
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '分割失败')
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

  try {
    const result = format === 'pdf' ? await exportToPdf(appStore.currentImage.id) : await exportToZip([appStore.currentImage.id])
    window.open(result.url, '_blank')
    ElMessage.success(`已生成 ${format.toUpperCase()} 导出文件`)
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '导出失败')
  }
}

onMounted(loadAvailableImages)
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
  flex-wrap: wrap;
}

.image-selector {
  min-width: 240px;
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

.metric-alert {
  margin-bottom: 14px;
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
