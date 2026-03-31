import client from './client'

export const getModels = async () => {
  const { data } = await client.get<{ models: Array<{ id: string; name: string; version: string; accuracy: number; size: string; createdAt: string; active: boolean }>; activeModel: string | null }>('/models')
  return data.models
}

export const switchModel = async (modelId: string) => {
  const { data } = await client.post<{ success: boolean; activeModel: string }>('/models/switch', { modelId })
  return data
}

export const uploadModel = async (_file: File, _metadata: { name: string; version: string }) => {
  return Promise.resolve({ id: 'pending-model-upload' })
}

export const deleteModel = async (_modelId: string) => Promise.resolve({ success: true })
