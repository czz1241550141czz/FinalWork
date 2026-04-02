<template>
  <div class="model-page">
    <el-card class="page-card glass-panel">
      <template #header>
        <div class="header-row">
          <div>
            <div class="section-title">模型管理</div>
            <div class="section-subtitle">管理员可上传、切换、删除模型权重（.pth）</div>
          </div>
          <div class="header-actions">
            <el-upload
              :show-file-list="false"
              :auto-upload="false"
              accept=".pth"
              :on-change="handleUploadChange"
            >
              <el-button type="primary" :loading="uploading">上传模型</el-button>
            </el-upload>
            <el-button @click="load" :loading="loading">刷新列表</el-button>
          </div>
        </div>
      </template>

      <el-table :data="models" v-loading="loading">
        <el-table-column prop="name" label="模型名称" />
        <el-table-column prop="version" label="版本" width="120" />
        <el-table-column prop="accuracy" label="准确率" width="140">
          <template #default="{ row }">{{ (row.accuracy * 100).toFixed(1) }}%</template>
        </el-table-column>
        <el-table-column prop="size" label="大小" width="120" />
        <el-table-column prop="createdAt" label="创建时间" width="140" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.active ? 'success' : 'info'">{{ row.active ? '当前生效' : '可切换' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220">
          <template #default="{ row }">
            <el-button size="small" :disabled="row.active || switching" @click="handleSwitch(row.id)">切换</el-button>
            <el-button
              size="small"
              type="danger"
              :disabled="row.active || deleting"
              @click="handleDelete(row.id)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!loading && models.length === 0" description="还没有可用模型，请先上传 .pth 权重文件" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox, type UploadFile } from 'element-plus'
import { deleteModel, getModels, switchModel, uploadModel } from '@/api/model'

const models = ref<any[]>([])
const loading = ref(false)
const switching = ref(false)
const uploading = ref(false)
const deleting = ref(false)

const load = async () => {
  loading.value = true
  try {
    models.value = await getModels()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '加载模型失败')
  } finally {
    loading.value = false
  }
}

const handleUploadChange = async (file: UploadFile) => {
  if (!file.raw) return
  const ext = file.name.split('.').pop()?.toLowerCase()
  if (ext !== 'pth') {
    ElMessage.warning('仅支持上传 .pth 权重文件')
    return
  }

  uploading.value = true
  try {
    await uploadModel(file.raw, { name: file.name, version: 'manual' })
    ElMessage.success('模型上传成功')
    await load()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '模型上传失败')
  } finally {
    uploading.value = false
  }
}

const handleSwitch = async (modelId: string) => {
  switching.value = true
  try {
    await switchModel(modelId)
    ElMessage.success('模型切换成功')
    await load()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || error?.message || '模型切换失败')
  } finally {
    switching.value = false
  }
}

const handleDelete = async (modelId: string) => {
  try {
    await ElMessageBox.confirm('确认删除该模型吗？删除后不可恢复。', '提示', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })

    deleting.value = true
    await deleteModel(modelId)
    ElMessage.success('模型删除成功')
    await load()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error?.response?.data?.detail || error?.message || '模型删除失败')
    }
  } finally {
    deleting.value = false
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
  align-items: center;
  gap: 10px;
}
</style>
