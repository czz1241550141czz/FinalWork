import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface ImageItem {
  id: string
  name: string
  url: string
  size: number
  type: string
  uploadTime: Date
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
}

export interface SegmentationResult {
  imageId: string
  maskUrl: string
  overlayUrl: string
  metrics: {
    dice: number
    iou: number
    precision: number
    recall: number
  } | null
  metricsAvailable?: boolean
  backend?: string
  backendNote?: string | null
  timestamp: Date
}

export const useAppStore = defineStore('app', () => {
  const currentImage = ref<ImageItem | null>(null)
  const segmentationResult = ref<SegmentationResult | null>(null)
  const batchResults = ref<SegmentationResult[]>([])
  const maskOpacity = ref(0.5)

  const setCurrentImage = (image: ImageItem) => {
    currentImage.value = image
  }

  const setSegmentationResult = (result: SegmentationResult) => {
    segmentationResult.value = result
  }

  const clearSegmentationResult = () => {
    segmentationResult.value = null
  }

  const addBatchResult = (result: SegmentationResult) => {
    batchResults.value.push(result)
  }

  const clearBatchResults = () => {
    batchResults.value = []
  }

  const setMaskOpacity = (opacity: number) => {
    maskOpacity.value = opacity
  }

  return {
    currentImage,
    segmentationResult,
    batchResults,
    maskOpacity,
    setCurrentImage,
    setSegmentationResult,
    clearSegmentationResult,
    addBatchResult,
    clearBatchResults,
    setMaskOpacity
  }
})
