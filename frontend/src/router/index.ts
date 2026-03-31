import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('../views/HomePage.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginPage.vue')
  },
  {
    path: '/upload',
    name: 'Upload',
    component: () => import('../views/UploadPage.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/visualization',
    name: 'Visualization',
    component: () => import('../views/VisualizationPage.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/batch',
    name: 'Batch',
    component: () => import('../views/BatchPage.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/model-management',
    name: 'ModelManagement',
    component: () => import('../views/ModelManagementPage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/system-logs',
    name: 'SystemLogs',
    component: () => import('../views/SystemLogsPage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/configuration',
    name: 'Configuration',
    component: () => import('../views/ConfigurationPage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫：检查认证和权限
router.beforeEach((to, _from, next) => {
  const isAuthenticated = localStorage.getItem('token') !== null
  const userRole = localStorage.getItem('userRole') // 'admin' or 'user'

  if (to.meta.requiresAuth && !isAuthenticated) {
    next('/login')
  } else if (to.meta.requiresAdmin && userRole !== 'admin') {
    next('/') // 重定向到主页
  } else {
    next()
  }
})

export default router