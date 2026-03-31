import client from './client'

export const login = async (username: string, password: string) => {
  const { data } = await client.post<{ token: string; role: string; name: string }>('/login', { username, password })
  return data
}

export const logout = async () => {
  const { data } = await client.post<{ success: boolean }>('/logout')
  return data
}

export const checkAuth = async () => {
  const { data } = await client.get<{ authenticated: boolean; user: any }>('/auth/check')
  return data
}
