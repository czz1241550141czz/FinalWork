import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface ImageItem {
  id: string
  name: string
  url: string
  size: number
  type: string
  uploadTime: Date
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
  }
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
    addBatchResult,
    clearBatchResults,
    setMaskOpacity
  }
})