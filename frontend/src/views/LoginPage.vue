<template>
  <div class="login-container">
    <div class="login-stage">
      <section class="intro-panel">
        <span class="eyebrow">Pathology AI Platform</span>
        <h1>更流畅地完成病理图像上传、分割和结果研判</h1>
        <p>
          面向肿瘤区域分割实验，统一管理数据上传、模型调用、指标可视化和批量任务进度。
        </p>

        <div class="intro-metrics">
          <div class="metric-card">
            <strong>0.89+</strong>
            <span>平均 Dice 参考值</span>
          </div>
          <div class="metric-card">
            <strong>3 Steps</strong>
            <span>上传到导出完整闭环</span>
          </div>
          <div class="metric-card">
            <strong>24/7</strong>
            <span>服务状态实时查看</span>
          </div>
        </div>
      </section>

      <section class="login-box glass-panel">
        <div class="login-header">
          <h2>登录系统</h2>
          <p>使用演示账号进入工作台</p>
        </div>

        <el-form
          ref="loginFormRef"
          :model="loginForm"
          :rules="loginRules"
          label-position="top"
          class="login-form"
        >
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="loginForm.username"
              placeholder="请输入用户名"
              size="large"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              size="large"
              show-password
            />
          </el-form-item>

          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-button"
            @click="handleLogin"
          >
            进入平台
          </el-button>
        </el-form>

        <div class="login-tips">
          <div>管理员：admin / admin</div>
          <div>普通用户：user / user</div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const loginFormRef = ref()
const loading = ref(false)

const loginForm = reactive({
  username: '',
  password: ''
})

const loginRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const handleLogin = async () => {
  try {
    await loginFormRef.value.validate()
    loading.value = true

    const result = await authStore.login(loginForm.username, loginForm.password)
    if (!result.success) {
      ElMessage.error(result.message || '登录失败')
      return
    }

    ElMessage.success('登录成功')
    router.push('/')
  } catch {
    ElMessage.error('登录失败，请检查用户名和密码')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background:
    radial-gradient(circle at left top, rgba(20, 145, 155, 0.24), transparent 34%),
    radial-gradient(circle at right bottom, rgba(245, 158, 11, 0.18), transparent 30%),
    linear-gradient(135deg, #082f49 0%, #134e4a 48%, #eff6ff 160%);
}

.login-stage {
  width: min(1180px, 100%);
  display: grid;
  grid-template-columns: 1.2fr 0.9fr;
  gap: 26px;
  align-items: stretch;
}

.intro-panel,
.login-box {
  border-radius: 28px;
  padding: 40px;
}

.intro-panel {
  color: #effffb;
  background:
    linear-gradient(155deg, rgba(8, 47, 73, 0.92), rgba(15, 118, 110, 0.9)),
    url('@/assets/hero.png') center/cover no-repeat;
  box-shadow: 0 28px 60px rgba(8, 47, 73, 0.24);
}

.eyebrow {
  display: inline-flex;
  padding: 8px 12px;
  border-radius: 999px;
  margin-bottom: 18px;
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  background: rgba(255, 255, 255, 0.12);
}

.intro-panel h1 {
  font-size: clamp(30px, 4vw, 46px);
  line-height: 1.15;
  margin-bottom: 18px;
}

.intro-panel p {
  max-width: 520px;
  color: rgba(239, 255, 251, 0.82);
  font-size: 16px;
}

.intro-metrics {
  margin-top: 40px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.metric-card {
  padding: 18px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(8px);
}

.metric-card strong {
  display: block;
  font-size: 24px;
  margin-bottom: 8px;
}

.metric-card span {
  font-size: 13px;
  color: rgba(239, 255, 251, 0.8);
}

.login-box {
  align-self: center;
}

.login-header h2 {
  font-size: 28px;
  color: #0f172a;
}

.login-header p {
  margin-top: 8px;
  color: #64748b;
}

.login-form {
  margin-top: 24px;
}

.login-button {
  width: 100%;
  height: 48px;
  margin-top: 8px;
  font-size: 15px;
  font-weight: 600;
}

.login-tips {
  margin-top: 24px;
  padding: 18px;
  border-radius: 20px;
  background: rgba(15, 118, 110, 0.08);
  color: #496173;
  display: grid;
  gap: 6px;
  font-size: 13px;
}

@media (max-width: 920px) {
  .login-stage {
    grid-template-columns: 1fr;
  }

  .intro-metrics {
    grid-template-columns: 1fr;
  }
}
</style>
