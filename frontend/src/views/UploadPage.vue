<template>
  <div class="upload-page">
    <section class="upload-hero glass-panel">
      <div>
        <span class="eyebrow">Upload Workspace</span>
        <h1>上传病理图像并准备分割</h1>
        <p>支持拖拽导入、批量预览、快速进入可视化页和公开数据集占位加载。</p>
      </div>

      <div class="hero-side">
        <div class="hero-chip">
          <strong>{{ fileList.length }}</strong>
          <span>待上传文件</span>
        </div>
        <div class="hero-chip">
          <strong>{{ previewImages.length }}</strong>
          <span>预览样本</span>
        </div>
      </div>
    </section>

    <section class="upload-grid">
      <el-card class="upload-card">
        <template #header>
          <div class="card-header">
            <span class="section-title">上传图像</span>
            <span class="section-subtitle">支持 .svs / .tif / .tiff / .png / .jpg / .jpeg</span>
          </div>
        </template>

        <el-upload
          class="upload-demo"
          drag
          multiple
          :auto-upload="false"
          :show-file-list="true"
          :before-upload="beforeUpload"
          :on-change="handleFileChange"
          :on-remove="handleRemove"
          :file-list="fileList"
          :limit="10"
          :on-exceed="handleExceed"
          accept=".svs,.tif,.tiff,.png,.jpg,.jpeg"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="el-upload__text">将文件拖拽到这里，或 <em>点击选择</em></div>
          <template #tip>
            <div class="el-upload__tip">单个文件不超过 100MB，建议优先上传高质量原始切片。</div>
          </template>
        </el-upload>

        <div class="upload-actions">
          <el-button type="primary" :loading="uploading" :disabled="fileList.length === 0" @click="handleStartUpload">
            开始上传
          </el-button>
          <el-button :disabled="fileList.length === 0" @click="handleClear">清空列表</el-button>
          <el-button type="success" :disabled="previewImages.length === 0" @click="router.push('/batch')">
            进入批量处理
          </el-button>
        </div>
      </el-card>

      <el-card class="dataset-card">
        <template #header>
          <div class="card-header">
            <span class="section-title">公开数据集</span>
            <span class="section-subtitle">用于演示加载入口与训练准备</span>
          </div>
        </template>

        <div class="dataset-panel">
          <strong>Camelyon16</strong>
          <p>包含乳腺癌淋巴结病理切片和标注，适合作为训练与验证示例数据。</p>
          <div class="dataset-tags">
            <el-tag type="success">推荐训练</el-tag>
            <el-tag type="info">WSI 数据</el-tag>
          </div>
          <div class="dataset-actions">
            <el-button type="primary" @click="handleLoadDataset('Camelyon16')">加载数据集</el-button>
            <el-button @click="handleViewDatasetInfo">查看说明</el-button>
          </div>
        </div>
      </el-card>
    </section>

    <section v-if="previewImages.length > 0" class="preview-section">
      <div class="preview-header">
        <div>
          <div class="section-title">上传预览</div>
          <div class="section-subtitle">确认文件信息后可直接进入分割或可视化流程</div>
        </div>
      </div>

      <el-row :gutter="20">
        <el-col v-for="image in previewImages" :key="image.id" :xs="24" :sm="12" :md="8">
          <el-card class="preview-card">
            <div class="preview-image">
              <img :src="image.url" :alt="image.name" />
              <div class="preview-overlay">
                <el-button type="primary" size="small" @click="handlePreview(image)">预览</el-button>
                <el-button type="success" size="small" @click="handleSegmentation(image)">分割</el-button>
                <el-button type="danger" size="small" @click="handleRemoveImage(image.id)">删除</el-button>
              </div>
            </div>
            <div class="preview-info">
              <h3>{{ image.name }}</h3>
              <p>大小：{{ formatFileSize(image.size) }}</p>
              <p>格式：{{ image.type || '未知类型' }}</p>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type UploadFile, type UploadFiles } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { uploadBatchImages } from '@/api/image'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const appStore = useAppStore()

const fileList = ref<UploadFile[]>([])
const previewImages = ref<any[]>([])
const uploading = ref(false)

const beforeUpload = (file: File) => {
  const allowedTypes = ['.svs', '.tif', '.tiff', '.png', '.jpg', '.jpeg']
  const fileExtension = `.${file.name.split('.').pop()?.toLowerCase()}`

  if (!allowedTypes.includes(fileExtension)) {
    ElMessage.error(`不支持的文件格式：${fileExtension}`)
    return false
  }

  if (file.size > 100 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 100MB')
    return false
  }

  return true
}

const handleFileChange = (_file: UploadFile, files: UploadFiles) => {
  fileList.value = [...files]
}

const handleStartUpload = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请先选择文件')
    return
  }

  uploading.value = true
  try {
    const files = fileList.value.map(item => item.raw).filter(Boolean) as File[]
    const results = await uploadBatchImages(files)
    previewImages.value = [...previewImages.value, ...results]
    fileList.value = []
    ElMessage.success(`成功上传 ${results.length} 个文件`)
  } catch {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const handleRemove = (_file: UploadFile, files: UploadFiles) => {
  fileList.value = [...files]
}

const handleExceed = () => {
  ElMessage.warning('最多只能上传 10 个文件')
}

const handleClear = () => {
  fileList.value = []
  ElMessage.info('文件列表已清空')
}

const handlePreview = (image: any) => {
  appStore.setCurrentImage({ ...image, uploadTime: new Date() })
  router.push('/visualization')
}

const handleSegmentation = async (image: any) => {
  appStore.setCurrentImage({ ...image, uploadTime: new Date() })
  ElMessage.success(`已将 ${image.name} 加入分割流程`)
  router.push('/visualization')
}

const handleRemoveImage = (imageId: string) => {
  ElMessageBox.confirm('确认删除这张预览图像吗？', '提示', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    previewImages.value = previewImages.value.filter(img => img.id !== imageId)
    ElMessage.success('删除成功')
  }).catch(() => undefined)
}

const handleLoadDataset = (datasetName: string) => {
  ElMessage.info(`正在准备加载 ${datasetName} 数据集`)
}

const handleViewDatasetInfo = () => {
  ElMessage.info('数据集说明页待接入')
}

const formatFileSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const index = Math.floor(Math.log(bytes) / Math.log(1024))
  return `${(bytes / Math.pow(1024, index)).toFixed(2)} ${units[index]}`
}

</script>

<style scoped>
.upload-page {
  display: grid;
  gap: 24px;
}

.upload-hero {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 18px;
  padding: 28px 30px;
  border-radius: 30px;
}

.eyebrow {
  display: inline-flex;
  padding: 8px 12px;
  border-radius: 999px;
  margin-bottom: 14px;
  background: rgba(20, 145, 155, 0.12);
  color: #0f766e;
  font-size: 12px;
  font-weight: 700;
}

.upload-hero h1 {
  font-size: clamp(28px, 4vw, 40px);
  color: #0f172a;
}

.upload-hero p {
  margin-top: 12px;
  color: #617385;
}

.hero-side {
  display: flex;
  gap: 12px;
}

.hero-chip {
  min-width: 120px;
  padding: 18px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.9);
  text-align: center;
}

.hero-chip strong {
  display: block;
  font-size: 30px;
  color: #0f172a;
}

.hero-chip span {
  font-size: 13px;
  color: #688094;
}

.upload-grid {
  display: grid;
  grid-template-columns: 1.3fr 0.7fr;
  gap: 24px;
}

.card-header {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.upload-icon {
  font-size: 56px;
  color: #14919b;
}

.upload-actions,
.dataset-actions {
  display: flex;
  gap: 10px;
  margin-top: 20px;
  flex-wrap: wrap;
}

.dataset-panel {
  display: grid;
  gap: 14px;
}

.dataset-panel strong {
  font-size: 20px;
  color: #0f172a;
}

.dataset-panel p {
  color: #607286;
}

.dataset-tags {
  display: flex;
  gap: 8px;
}

.preview-header {
  margin-bottom: 18px;
}

.preview-card {
  margin-bottom: 20px;
}

.preview-image {
  position: relative;
  height: 220px;
  overflow: hidden;
  border-radius: 20px;
}

.preview-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.25s ease;
}

.preview-image:hover img {
  transform: scale(1.04);
}

.preview-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  opacity: 0;
  background: linear-gradient(180deg, transparent, rgba(15, 23, 42, 0.68));
  transition: opacity 0.25s ease;
}

.preview-image:hover .preview-overlay {
  opacity: 1;
}

.preview-info {
  padding-top: 16px;
}

.preview-info h3 {
  font-size: 16px;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.preview-info p {
  margin-top: 6px;
  color: #64748b;
  font-size: 13px;
}

@media (max-width: 980px) {
  .upload-grid,
  .upload-hero {
    grid-template-columns: 1fr;
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
