export const getSystemLogs = async (page = 1, limit = 50) => {
  return new Promise<{ logs: Array<{ id: string; level: string; message: string; timestamp: string; module: string; user: string; ip: string }>; total: number }>((resolve) => {
    setTimeout(() => {
      const logs = Array.from({ length: Math.min(limit, 12) }, (_, index) => ({
        id: `log_${page}_${index}`,
        level: ['INFO', 'WARNING', 'ERROR'][Math.floor(Math.random() * 3)],
        message: `第 ${index + 1} 条系统日志，记录模型调用与任务流转情况。`,
        timestamp: new Date(Date.now() - index * 60000).toISOString(),
        module: ['auth', 'api', 'model', 'image', 'system'][Math.floor(Math.random() * 5)],
        user: ['admin', 'user'][Math.floor(Math.random() * 2)],
        ip: `192.168.1.${Math.floor(Math.random() * 200) + 1}`
      }))
      resolve({ logs, total: 120 })
    }, 400)
  })
}

export const clearCache = async () => Promise.resolve({ success: true })

export const getSystemConfig = async () => {
  return Promise.resolve({
    defaultModelPath: '/models/best_v1.pth',
    gpuEnabled: true,
    maxUploadSize: 1024 * 1024 * 100,
    allowedFormats: ['.svs', '.tif', '.tiff', '.png', '.jpg', '.jpeg'],
    preprocessingOptions: {
      whiteBalance: true,
      colorNormalization: true,
      augmentation: false
    }
  })
}

export const updateSystemConfig = async (_config: any) => Promise.resolve({ success: true })
