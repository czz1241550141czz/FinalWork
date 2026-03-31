<template>
  <div class="home-page">
    <section class="hero-panel glass-panel">
      <div class="hero-copy">
        <span class="eyebrow">欢迎回来，{{ userName }}</span>
        <h1>病理图像分割工作台</h1>
        <p>
          用更清晰的入口管理图像上传、模型推理、批量处理和结果追踪，让实验流程更连贯。
        </p>

        <div class="hero-actions">
          <el-button type="primary" size="large" @click="router.push('/upload')">开始上传</el-button>
          <el-button size="large" @click="router.push('/visualization')">查看结果</el-button>
        </div>
      </div>

      <div class="hero-highlight">
        <div class="highlight-card">
          <span>本周处理量</span>
          <strong>128 张</strong>
          <small>较上周提升 18%</small>
        </div>
        <div class="highlight-card accent">
          <span>系统状态</span>
          <strong>Stable</strong>
          <small>最近一次检查：{{ stats.lastCheck }}</small>
        </div>
      </div>
    </section>

    <section class="stats-grid">
      <el-card v-for="item in statCards" :key="item.title" class="stat-card">
        <div class="stat-top">
          <div>
            <div class="stat-title">{{ item.title }}</div>
            <div class="stat-value">{{ item.value }}</div>
          </div>
          <div class="stat-icon" :style="{ background: item.iconBg }">
            <el-icon :size="22" :color="item.iconColor">
              <component :is="item.icon" />
            </el-icon>
          </div>
        </div>
        <div class="stat-desc">{{ item.desc }}</div>
      </el-card>
    </section>

    <section class="content-grid">
      <el-card class="quick-panel">
        <template #header>
          <div class="panel-header">
            <div>
              <div class="section-title">快速入口</div>
              <div class="section-subtitle">常用操作一键进入</div>
            </div>
          </div>
        </template>

        <div class="quick-actions">
          <button
            v-for="action in quickActions"
            :key="action.title"
            class="quick-action"
            @click="router.push(action.route)"
          >
            <el-icon :size="26"><component :is="action.icon" /></el-icon>
            <strong>{{ action.title }}</strong>
            <span>{{ action.desc }}</span>
          </button>
        </div>
      </el-card>

      <el-card class="activity-panel">
        <template #header>
          <div class="panel-header">
            <div>
              <div class="section-title">最近活动</div>
              <div class="section-subtitle">跟踪分割流程和系统动作</div>
            </div>
          </div>
        </template>

        <div class="activity-list">
          <div v-for="activity in recentActivities" :key="activity.id" class="activity-item">
            <div class="activity-time">{{ activity.timestamp }}</div>
            <div class="activity-body">
              <strong>{{ activity.tag }}</strong>
              <p>{{ activity.description }}</p>
            </div>
          </div>
        </div>
      </el-card>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Picture,
  TrendCharts,
  Collection,
  Clock,
  Upload,
  Grid,
  DataAnalysis
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const userName = computed(() => authStore.userName || '访客用户')

const stats = ref({
  processedImages: 42,
  avgDice: 0.892,
  availableModels: 3,
  lastCheck: '2026-03-31 11:28'
})

const statCards = computed(() => [
  {
    title: '已处理图像',
    value: `${stats.value.processedImages} 张`,
    desc: '支持病理切片与常规图像格式',
    icon: Picture,
    iconBg: 'rgba(20, 145, 155, 0.12)',
    iconColor: '#14919b'
  },
  {
    title: '平均 Dice',
    value: stats.value.avgDice.toFixed(3),
    desc: '当前演示环境中的参考分割质量',
    icon: TrendCharts,
    iconBg: 'rgba(245, 158, 11, 0.14)',
    iconColor: '#d97706'
  },
  {
    title: '可用模型',
    value: `${stats.value.availableModels} 个`,
    desc: '可在模型管理页查看与切换',
    icon: Collection,
    iconBg: 'rgba(34, 197, 94, 0.14)',
    iconColor: '#16a34a'
  },
  {
    title: '系统状态',
    value: '运行正常',
    desc: `最后检查：${stats.value.lastCheck}`,
    icon: Clock,
    iconBg: 'rgba(59, 130, 246, 0.14)',
    iconColor: '#2563eb'
  }
])

const quickActions = [
  { title: '上传图像', desc: '拖拽上传并建立预览队列', route: '/upload', icon: Upload },
  { title: '批量处理', desc: '批量执行分割并导出结果', route: '/batch', icon: Grid },
  { title: '可视化分析', desc: '查看掩码、叠加图与指标', route: '/visualization', icon: DataAnalysis }
]

const recentActivities = ref([
  {
    id: 1,
    timestamp: '11:20',
    tag: '图像上传',
    description: '新增病理切片 patient_001.svs，已进入待分割队列。'
  },
  {
    id: 2,
    timestamp: '10:46',
    tag: '分割完成',
    description: 'Dice 指标达到 0.92，结果已推送到可视化页面。'
  },
  {
    id: 3,
    timestamp: '09:35',
    tag: '配置更新',
    description: '当前环境启用了 GPU 推理与颜色归一化预处理。'
  }
])
</script>

<style scoped>
.home-page {
  display: grid;
  gap: 24px;
}

.hero-panel {
  display: grid;
  grid-template-columns: 1.3fr 0.9fr;
  gap: 24px;
  padding: 30px;
  border-radius: 32px;
}

.eyebrow {
  display: inline-flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 999px;
  margin-bottom: 16px;
  background: rgba(20, 145, 155, 0.12);
  color: #0f766e;
  font-size: 12px;
  font-weight: 700;
}

.hero-copy h1 {
  font-size: clamp(30px, 5vw, 46px);
  line-height: 1.08;
  color: #0f172a;
}

.hero-copy p {
  margin-top: 16px;
  max-width: 700px;
  color: #5b6d80;
  font-size: 16px;
}

.hero-actions {
  display: flex;
  gap: 12px;
  margin-top: 28px;
}

.hero-highlight {
  display: grid;
  gap: 16px;
}

.highlight-card {
  min-height: 140px;
  padding: 24px;
  border-radius: 28px;
  color: #fff;
  background: linear-gradient(145deg, #0f766e, #134e4a);
  box-shadow: var(--shadow-md);
}

.highlight-card.accent {
  background: linear-gradient(145deg, #0f172a, #1d4ed8);
}

.highlight-card span,
.highlight-card small {
  display: block;
  opacity: 0.82;
}

.highlight-card strong {
  display: block;
  margin: 12px 0 8px;
  font-size: 34px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.stat-card {
  border-radius: 24px;
}

.stat-top {
  display: flex;
  justify-content: space-between;
  gap: 14px;
}

.stat-title {
  font-size: 13px;
  color: #738396;
}

.stat-value {
  margin-top: 8px;
  font-size: 28px;
  font-weight: 700;
  color: #0f172a;
}

.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 18px;
  display: grid;
  place-items: center;
}

.stat-desc {
  margin-top: 18px;
  color: #64748b;
  font-size: 13px;
}

.content-grid {
  display: grid;
  grid-template-columns: 0.95fr 1.05fr;
  gap: 24px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.quick-actions {
  display: grid;
  gap: 14px;
}

.quick-action {
  width: 100%;
  border: none;
  text-align: left;
  padding: 18px 20px;
  border-radius: 22px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(240, 247, 247, 0.94));
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.quick-action:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-sm);
}

.quick-action strong {
  display: block;
  margin: 12px 0 6px;
  color: #0f172a;
  font-size: 16px;
}

.quick-action span {
  color: #64748b;
  font-size: 13px;
}

.activity-list {
  display: grid;
  gap: 16px;
}

.activity-item {
  display: grid;
  grid-template-columns: 72px 1fr;
  gap: 14px;
  padding: 16px;
  border-radius: 20px;
  background: rgba(247, 250, 252, 0.88);
}

.activity-time {
  font-size: 12px;
  color: #0f766e;
  font-weight: 700;
}

.activity-body strong {
  color: #0f172a;
}

.activity-body p {
  margin-top: 6px;
  color: #607286;
}

@media (max-width: 980px) {
  .hero-panel,
  .content-grid,
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
