<template>
  <div class="layout-container">
    <div class="layout-backdrop"></div>

    <el-header class="header glass-panel">
      <div class="header-left">
        <div class="brand-block">
          <div class="brand-icon">AI</div>
          <div>
            <div class="brand-title">病理图像分割平台</div>
            <div class="brand-subtitle">Tumor Region Segmentation Workspace</div>
          </div>
        </div>

        <el-menu
          :default-active="activeMenu"
          mode="horizontal"
          :router="true"
          class="horizontal-menu"
          @select="handleMenuSelect"
        >
          <el-menu-item index="/">首页</el-menu-item>
          <el-menu-item index="/upload">图像上传</el-menu-item>
          <el-menu-item index="/visualization">结果可视化</el-menu-item>
          <el-menu-item index="/batch">批量处理</el-menu-item>
          <el-menu-item v-if="isAdmin" index="/model-management">模型管理</el-menu-item>
          <el-menu-item v-if="isAdmin" index="/system-logs">系统日志</el-menu-item>
          <el-menu-item v-if="isAdmin" index="/configuration">系统配置</el-menu-item>
        </el-menu>
      </div>

      <div class="header-right">
        <div class="status-chip">
          <span class="dot"></span>
          在线运行
        </div>

        <el-dropdown @command="handleUserCommand">
          <span class="user-dropdown">
            <el-avatar :size="36" :src="userAvatar" class="user-avatar">
              {{ userNameFirstChar }}
            </el-avatar>
            <span class="user-meta">
              <strong>{{ userName }}</strong>
              <small>{{ isAdmin ? '管理员' : '普通用户' }}</small>
            </span>
            <el-icon class="dropdown-icon">
              <ArrowDown />
            </el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">个人资料</el-dropdown-item>
              <el-dropdown-item command="settings">偏好设置</el-dropdown-item>
              <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <main class="main-content">
      <div class="page-shell">
        <slot />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const activeMenu = computed(() => route.path)
const isAdmin = computed(() => authStore.isAdmin())
const userName = computed(() => authStore.userName || '访客用户')
const userNameFirstChar = computed(() => userName.value.charAt(0).toUpperCase())
const userAvatar = ref('')

const handleMenuSelect = (_index: string) => {}

const handleUserCommand = (command: string) => {
  if (command === 'logout') {
    handleLogout()
    return
  }

  ElMessage.info(command === 'profile' ? '个人资料页待接入' : '偏好设置页待接入')
}

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确认退出当前账号吗？', '提示', {
      confirmButtonText: '确认退出',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await authStore.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  } catch {
    return
  }
}
</script>

<style scoped>
.layout-container {
  position: relative;
  min-height: 100vh;
}

.layout-backdrop {
  position: fixed;
  inset: 0;
  background:
    radial-gradient(circle at 12% 18%, rgba(20, 145, 155, 0.14), transparent 24%),
    radial-gradient(circle at 88% 16%, rgba(245, 158, 11, 0.12), transparent 20%);
  pointer-events: none;
}

.header {
  position: sticky;
  top: 16px;
  z-index: 20;
  width: min(1320px, calc(100% - 24px));
  margin: 16px auto 0;
  padding: 0 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 78px;
  border-radius: 24px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 28px;
  min-width: 0;
}

.brand-block {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 240px;
}

.brand-icon {
  width: 44px;
  height: 44px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  color: #fff;
  font-weight: 700;
  letter-spacing: 0.08em;
  background: linear-gradient(135deg, #14919b, #0f766e);
  box-shadow: 0 16px 30px rgba(20, 145, 155, 0.26);
}

.brand-title {
  font-size: 18px;
  font-weight: 700;
  color: #102033;
}

.brand-subtitle {
  font-size: 12px;
  color: #6a7b8b;
}

.horizontal-menu {
  min-width: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 14px;
}

.status-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: rgba(20, 145, 155, 0.1);
  border-radius: 999px;
  color: #0f766e;
  font-size: 13px;
  font-weight: 600;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 6px rgba(34, 197, 94, 0.12);
}

.user-dropdown {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px 8px 8px;
  border-radius: 999px;
  cursor: pointer;
  background: rgba(255, 255, 255, 0.78);
}

.user-avatar {
  background: linear-gradient(135deg, #f59e0b, #d97706);
  color: #fff;
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.user-meta strong {
  font-size: 14px;
  color: #102033;
}

.user-meta small {
  font-size: 12px;
  color: #7a8797;
}

.dropdown-icon {
  color: #708090;
}

.main-content {
  padding: 34px 0 28px;
}

@media (max-width: 1080px) {
  .header {
    position: static;
    width: calc(100% - 24px);
    margin-top: 12px;
    padding: 14px 16px;
    flex-direction: column;
    align-items: stretch;
    gap: 14px;
  }

  .header-left,
  .header-right {
    flex-wrap: wrap;
  }
}
</style>
