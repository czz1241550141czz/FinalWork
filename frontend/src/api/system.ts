import client from './client'

export const getSystemLogs = async (page = 1, limit = 50) => {
  const { data } = await client.get<{ logs: Array<{ id: string; level: string; message: string; timestamp: string; module: string; user: string; ip: string }>; total: number }>('/logs', {
    params: { page, limit }
  })
  return data
}

export const clearCache = async () => {
  const { data } = await client.post<{ success: boolean }>('/cache/clear')
  return data
}

export const getSystemConfig = async () => {
  const { data } = await client.get<{
    defaultModelPath: string
    gpuEnabled: boolean
    maxUploadSize: number
    allowedFormats: string[]
    preprocessingOptions: {
      whiteBalance: boolean
      colorNormalization: boolean
      augmentation: boolean
      sliceWSI: boolean
    }
  }>('/config')
  return data
}

export const updateSystemConfig = async (config: any) => {
  const { data } = await client.put<{ success: boolean }>('/config', config)
  return data
}
