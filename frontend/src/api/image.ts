export const uploadImage = async (file: File) => {
  const formData = new FormData()
  formData.append('image', file)

  return new Promise<{ id: string; name: string; url: string; size: number; type: string }>((resolve) => {
    setTimeout(() => {
      resolve({
        id: `img_${Date.now()}`,
        name: file.name,
        url: URL.createObjectURL(file),
        size: file.size,
        type: file.type || 'image/*'
      })
    }, 600)
  })
}

export const uploadBatchImages = async (files: File[]) => {
  const formData = new FormData()
  files.forEach(file => formData.append('images', file))
  return Promise.all(files.map(file => uploadImage(file)))
}

export const runSegmentation = async (imageId: string) => {
  return new Promise<{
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
  }>((resolve) => {
    setTimeout(() => {
      const dice = 0.85 + Math.random() * 0.1
      const iou = 0.8 + Math.random() * 0.1
      const precision = 0.88 + Math.random() * 0.1
      const recall = 0.82 + Math.random() * 0.1

      resolve({
        imageId,
        maskUrl: 'https://via.placeholder.com/512x512/ef4444/ffffff?text=Mask',
        overlayUrl: 'https://via.placeholder.com/512x512/f59e0b/ffffff?text=Overlay',
        metrics: { dice, iou, precision, recall },
        timestamp: new Date()
      })
    }, 1600)
  })
}

export const runBatchSegmentation = async (imageIds: string[]) => Promise.all(imageIds.map(id => runSegmentation(id)))

export const exportToPdf = async (_imageId: string) => Promise.resolve({ url: '#' })

export const exportToZip = async (_imageIds: string[]) => Promise.resolve({ url: '#' })
