export const login = async (username: string, password: string) => {
  return new Promise<{ token: string; role: string; name: string }>((resolve, reject) => {
    setTimeout(() => {
      if (username === 'admin' && password === 'admin') {
        resolve({
          token: 'fake-jwt-token-admin',
          role: 'admin',
          name: '系统管理员'
        })
      } else if (username === 'user' && password === 'user') {
        resolve({
          token: 'fake-jwt-token-user',
          role: 'user',
          name: '实验室用户'
        })
      } else {
        reject(new Error('用户名或密码错误'))
      }
    }, 500)
  })
}

export const logout = async () => Promise.resolve()

export const checkAuth = async () => Promise.resolve({ authenticated: true })
