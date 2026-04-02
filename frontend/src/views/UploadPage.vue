<template>
  <div class="upload-page">
    <section class="upload-hero glass-panel">
      <div>
        <span class="eyebrow">Upload Workspace</span>
        <h1>上传病理图像并准备分割</h1>
        <p>支持单文件上传、文件夹批量导入、Camelyon16 快捷加载与掩码配对上传。</p>
      </div>

      <div class="hero-side">
        <div class="hero-chip">
          <strong>{{ fileList.length }}</strong>
          <span>待上传文件</span>
        </div>
        <div class="hero-chip">
          <strong>{{ previewImages.length }}</strong>
          <span>已入库样本</span>
        </div>
      </div>
    </section>

    <section class="upload-grid">
      <el-card class="upload-card">
        <template #header>
          <div class="card-header">
            <span class="section-title">导入图像</span>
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
          :limit="30"
          :on-exceed="handleExceed"
          accept=".svs,.tif,.tiff,.png,.jpg,.jpeg"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="el-upload__text">将文件拖拽到这里，或 <em>点击选择</em></div>
          <template #tip>
            <div class="el-upload__tip">单个文件不超过 100MB，patch 建议 512x512。</div>
          </template>
        </el-upload>

        <input
          ref="folderInputRef"
          class="hidden-folder-input"
          type="file"
          webkitdirectory
          directory
          multiple
          @change="handleFolderSelected"
        />

        <div class="upload-actions">
          <el-button type="primary" :loading="uploading" :disabled="fileList.length === 0" @click="handleStartUpload">
            开始上传
          </el-button>
          <el-button :loading="folderUploading" @click="pickFolder">导入文件夹</el-button>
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
            <span class="section-subtitle">预配置 Camelyon16 训练路径，支持一键加载</span>
          </div>
        </template>

        <div class="dataset-panel">
          <strong>Camelyon16</strong>
          <p>乳腺癌淋巴结病理切片数据集，适合训练与验证。</p>
          <div class="dataset-tags">
            <el-tag type="success">推荐训练</el-tag>
            <el-tag type="info">WSI</el-tag>
          </div>
          <div class="dataset-actions">
            <el-button type="primary" :loading="datasetLoading" @click="handleLoadDataset('Camelyon16')">加载数据集</el-button>
            <el-button @click="handleViewDatasetInfo">查看路径说明</el-button>
          </div>
        </div>
      </el-card>
    </section>

    <el-card class="mask-card">
      <template #header>
        <div class="card-header">
          <span class="section-title">手动标注上传</span>
          <span class="section-subtitle">支持图片掩码或 PyTorch `.pt` 掩码并与图像配对，用于监督训练或验证</span>
        </div>
      </template>

      <div class="mask-grid">
        <el-select v-model="selectedImageId" placeholder="选择已上传图像" filterable clearable>
          <el-option v-for="item in previewImages" :key="item.id" :label="item.name" :value="item.id" />
        </el-select>

        <input ref="maskInputRef" type="file" accept=".png,.jpg,.jpeg,.tif,.tiff,.svs,.pt" @change="handleMaskFileChange" />

        <el-button type="primary" :loading="maskUploading" @click="handleUploadMask">上传并配对掩码</el-button>
      </div>
      <p v-if="selectedMaskFile" class="mask-file-tip">当前掩码文件：{{ selectedMaskFile.name }}</p>
    </el-card>

    <section v-if="previewImages.length > 0" class="preview-section">
      <div class="preview-header">
        <div>
          <div class="section-title">样本预览</div>
          <div class="section-subtitle">支持查看基础信息、进入分割、查看掩码绑定状态</div>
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
              <p>类型：{{ image.imageType.toUpperCase() }}</p>
              <p v-if="image.patchSize">Patch 尺寸：{{ image.patchSize[0] }} x {{ image.patchSize[1] }}</p>
              <p v-if="image.imageType === 'patch'">512合规：{{ image.isPatch512 ? '是' : '否' }}</p>
              <p>掩码状态：{{ image.maskUrl ? '已上传' : '未上传' }}</p>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type UploadFile, type UploadFiles } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { deleteImage, getDatasetInfo, listImages, loadDataset, type UploadedImage, uploadBatchImages, uploadMaskForImage } from '@/api/image'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const appStore = useAppStore()

const fileList = ref<UploadFile[]>([])
const previewImages = ref<UploadedImage[]>([])
const uploading = ref(false)
const folderUploading = ref(false)
const datasetLoading = ref(false)
const maskUploading = ref(false)

const folderInputRef = ref<HTMLInputElement | null>(null)
const maskInputRef = ref<HTMLInputElement | null>(null)
const selectedImageId = ref('')
const selectedMaskFile = ref<File | null>(null)

const beforeUpload = (file: File) => {
  const allowedTypes = ['.svs', '.tif', '.tiff', '.png', '.jpg', '.jpeg']
  const fileExtension = `.${file.name.split('.').pop()?.toLowerCase()}`

  if (!allowedTypes.includes(fileExtension)) {
    ElMessage.error(`不支持的文件格式: ${fileExtension}`)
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

const notifyRejected = (rejected: Array<{ name: string; reason: string }>) => {
  if (rejected.length === 0) return
  const sample = rejected.slice(0, 3).map((item) => `${item.name}: ${item.reason}`).join(' | ')
  ElMessage.warning(`已过滤 ${rejected.length} 个文件。${sample}`)
}

const mergeAccepted = (accepted: UploadedImage[]) => {
  const existingMap = new Map(previewImages.value.map((item) => [item.id, item]))
  accepted.forEach((item) => existingMap.set(item.id, item))
  previewImages.value = Array.from(existingMap.values())
}

const loadStoredImages = async () => {
  try {
    const response = await listImages()
    previewImages.value = response.images
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '加载历史样本失败')
  }
}

const handleStartUpload = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请先选择文件')
    return
  }

  uploading.value = true
  try {
    const files = fileList.value.map((item) => item.raw).filter(Boolean) as File[]
    const result = await uploadBatchImages(files, 'manual')
    mergeAccepted(result.accepted)
    notifyRejected(result.rejected)
    fileList.value = []
    ElMessage.success(`成功导入 ${result.summary.accepted} 个文件`)
  } catch (error: any) {
    ElMessage.error(error?.message || '上传失败')
  } finally {
    uploading.value = false
  }
}

const pickFolder = () => {
  folderInputRef.value?.click()
}

const handleFolderSelected = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const files = Array.from(target.files || [])
  if (files.length === 0) return

  folderUploading.value = true
  try {
    const result = await uploadBatchImages(files, 'folder')
    mergeAccepted(result.accepted)
    notifyRejected(result.rejected)
    ElMessage.success(`文件夹导入完成，成功 ${result.summary.accepted} 个`)
  } catch (error: any) {
    ElMessage.error(error?.message || '文件夹导入失败')
  } finally {
    folderUploading.value = false
    target.value = ''
  }
}

const handleRemove = (_file: UploadFile, files: UploadFiles) => {
  fileList.value = [...files]
}

const handleExceed = () => {
  ElMessage.warning('单次最多选择 30 个文件')
}

const handleClear = () => {
  fileList.value = []
  ElMessage.info('文件列表已清空')
}

const handlePreview = (image: UploadedImage) => {
  appStore.setCurrentImage({ ...image, type: image.type || 'image/*', uploadTime: new Date() })
  router.push('/visualization')
}

const handleSegmentation = async (image: UploadedImage) => {
  appStore.setCurrentImage({ ...image, type: image.type || 'image/*', uploadTime: new Date() })
  ElMessage.success(`已将 ${image.name} 加入分割流程`)
  router.push('/visualization')
}

const handleRemoveImage = (imageId: string) => {
  ElMessageBox.confirm('确认删除这张预览图像吗？', '提示', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    type: 'warning'
  })
    .then(() => {
      return deleteImage(imageId).then(() => {
        previewImages.value = previewImages.value.filter((img) => img.id !== imageId)
        if (selectedImageId.value === imageId) selectedImageId.value = ''
        ElMessage.success('删除成功')
      })
    })
    .catch(() => undefined)
}

const handleLoadDataset = async (datasetName: string) => {
  datasetLoading.value = true
  try {
    const result = await loadDataset(datasetName, 50)
    mergeAccepted(result.accepted)
    notifyRejected(result.rejected)
    ElMessage.success(`${datasetName} 已加载 ${result.summary.accepted} 个样本`)
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '数据集加载失败')
  } finally {
    datasetLoading.value = false
  }
}

const handleViewDatasetInfo = async () => {
  try {
    const info = await getDatasetInfo('Camelyon16')
    ElMessage.info(`Camelyon16 路径: ${info.path || '未配置'} | 可用: ${info.available ? '是' : '否'}`)
  } catch (error: any) {
    ElMessage.error(error?.message || '获取数据集信息失败')
  }
}

const handleMaskFileChange = (event: Event) => {
  const target = event.target as HTMLInputElement
  selectedMaskFile.value = target.files?.[0] || null
}

const handleUploadMask = async () => {
  if (!selectedImageId.value) {
    ElMessage.warning('请先选择图像')
    return
  }
  if (!selectedMaskFile.value) {
    ElMessage.warning('请先选择掩码文件')
    return
  }

  maskUploading.value = true
  try {
    const res = await uploadMaskForImage(selectedImageId.value, selectedMaskFile.value)
    previewImages.value = previewImages.value.map((item) =>
      item.id === selectedImageId.value ? { ...item, maskUrl: res.maskUrl } : item
    )
    ElMessage.success(selectedMaskFile.value.name.endsWith('.pt') ? 'PT 掩码已转换并配对成功' : '掩码上传并配对成功')
    selectedMaskFile.value = null
    if (maskInputRef.value) maskInputRef.value.value = ''
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '掩码上传失败')
  } finally {
    maskUploading.value = false
  }
}

const formatFileSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const index = Math.floor(Math.log(bytes) / Math.log(1024))
  return `${(bytes / Math.pow(1024, index)).toFixed(2)} ${units[index]}`
}

onMounted(loadStoredImages)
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

.mask-card {
  border-radius: 26px;
}

.mask-grid {
  display: grid;
  grid-template-columns: 1fr 1fr auto;
  gap: 12px;
  align-items: center;
}

.mask-file-tip {
  margin-top: 10px;
  color: #64748b;
  font-size: 13px;
}

.hidden-folder-input {
  display: none;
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

  .mask-grid {
    grid-template-columns: 1fr;
  }
}
</style>
