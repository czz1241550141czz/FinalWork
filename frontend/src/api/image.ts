import client from './client'

export interface UploadedImage {
  id: string
  name: string
  url: string
  size: number
  type: string
  imageType: 'wsi' | 'patch' | 'unknown'
  patchSize?: [number, number] | null
  isPatch512: boolean
  maskUrl?: string | null
  predMaskUrl?: string | null
  overlayUrl?: string | null
  lastMetrics?: {
    dice: number
    iou: number
    precision: number
    recall: number
  } | null
  metricsAvailable?: boolean
  lastSegmentedAt?: string | null
  sourceType?: string | null
  createdAt?: string | null
}

interface UploadBatchResponse {
  accepted: UploadedImage[]
  rejected: Array<{ name: string; reason: string }>
  summary: { accepted: number; rejected: number }
}

export const uploadBatchImages = async (files: File[], source = 'manual') => {
  const formData = new FormData()
  files.forEach((file) => formData.append('images', file))
  formData.append('source', source)
  const { data } = await client.post<UploadBatchResponse>('/upload/batch', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return data
}

export const uploadImage = async (file: File) => {
  const result = await uploadBatchImages([file])
  if (result.accepted.length === 0) {
    throw new Error(result.rejected[0]?.reason || 'Upload failed')
  }
  return result.accepted[0]
}

export const importFolderByPath = async (folderPath: string, recursive = true) => {
  const { data } = await client.post<UploadBatchResponse & { folder: string }>('/upload/folder', {
    folderPath,
    recursive
  })
  return data
}

export const listImages = async () => {
  const { data } = await client.get<{ images: UploadedImage[]; total: number }>('/images')
  return data
}

export const getDatasetInfo = async (datasetName: string) => {
  const { data } = await client.get<{
    datasetName: string
    path: string | null
    configured: boolean
    available: boolean
    description: string
  }>(`/datasets/${datasetName}`)
  return data
}

export const loadDataset = async (datasetName: string, limit = 50) => {
  const { data } = await client.post<UploadBatchResponse & { datasetName: string; sourcePath: string }>('/datasets/load', {
    datasetName,
    limit
  })
  return data
}

export const splitDataset = async (withMasksOnly = true, seed = 42) => {
  const { data } = await client.post<{ split: { train: string[]; val: string[]; test: string[] }; indexPath: string }>('/dataset/split', {
    withMasksOnly,
    seed
  })
  return data
}

export const uploadMaskForImage = async (imageId: string, maskFile: File) => {
  const formData = new FormData()
  formData.append('imageId', imageId)
  formData.append('mask', maskFile)
  const { data } = await client.post<{ imageId: string; maskUrl: string; message: string }>('/masks/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return data
}

export const runSegmentation = async (imageId: string) => {
  const { data } = await client.post<{
    imageId: string
    maskUrl: string
    overlayUrl: string
    metrics: {
      dice: number
      iou: number
      precision: number
      recall: number
    } | null
    metricsAvailable: boolean
    backend: string
    backendNote?: string | null
    timestamp: string
  }>('/segment', { imageId })

  return {
    ...data,
    timestamp: new Date(data.timestamp)
  }
}

export const deleteImage = async (imageId: string) => {
  const { data } = await client.post<{ success: boolean; imageId: string }>('/images/delete', { imageId })
  return data
}

export const runBatchSegmentation = async (imageIds: string[]) => Promise.all(imageIds.map((id) => runSegmentation(id)))

export const exportToPdf = async (imageId: string) => {
  const { data } = await client.post<{ url: string }>('/export/pdf', { imageId })
  return data
}

export const exportToZip = async (imageIds: string[]) => {
  const { data } = await client.post<{ url: string }>('/export/zip', { imageIds })
  return data
}
