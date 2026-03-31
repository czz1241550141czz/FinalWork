import { defineStore } from 'pinia'
import { ref } from 'vue'
import { login as apiLogin, logout as apiLogout } from '../api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('token'))
  const userRole = ref<string | null>(localStorage.getItem('userRole'))
  const userName = ref<string | null>(localStorage.getItem('userName'))

  const isAuthenticated = ref(!!token.value)

  const login = async (username: string, password: string) => {
    try {
      const response = await apiLogin(username, password)
      token.value = response.token
      userRole.value = response.role
      userName.value = response.name
      isAuthenticated.value = true

      localStorage.setItem('token', response.token)
      localStorage.setItem('userRole', response.role)
      localStorage.setItem('userName', response.name)

      return { success: true }
    } catch (error) {
      return { success: false, message: error instanceof Error ? error.message : '登录失败' }
    }
  }

  const logout = async () => {
    try {
      await apiLogout()
    } finally {
      token.value = null
      userRole.value = null
      userName.value = null
      isAuthenticated.value = false
      localStorage.removeItem('token')
      localStorage.removeItem('userRole')
      localStorage.removeItem('userName')
    }
  }

  const isAdmin = () => userRole.value === 'admin'

  return {
    token,
    userRole,
    userName,
    isAuthenticated,
    login,
    logout,
    isAdmin
  }
})
