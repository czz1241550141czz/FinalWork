export const getModels = async () => {
  return new Promise<Array<{ id: string; name: string; version: string; accuracy: number; size: string; createdAt: string }>>((resolve) => {
    setTimeout(() => {
      resolve([
        { id: '1', name: '改进 U-Net with CBAM', version: 'v1.0', accuracy: 0.92, size: '45.2 MB', createdAt: '2026-01-15' },
        { id: '2', name: '改进 U-Net Multi-scale', version: 'v1.1', accuracy: 0.94, size: '48.7 MB', createdAt: '2026-02-20' },
        { id: '3', name: '基础 U-Net', version: 'v0.9', accuracy: 0.88, size: '42.3 MB', createdAt: '2026-01-10' }
      ])
    }, 400)
  })
}

export const switchModel = async (_modelId: string) => Promise.resolve({ success: true })

export const uploadModel = async (file: File, metadata: { name: string; version: string }) => {
  const formData = new FormData()
  formData.append('model', file)
  formData.append('name', metadata.name)
  formData.append('version', metadata.version)
  return Promise.resolve({ id: 'new-model-id' })
}

export const deleteModel = async (_modelId: string) => Promise.resolve({ success: true })
