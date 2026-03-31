# 基于改进U-Net的病理图像肿瘤区域分割系统 - 前端

## 📋 项目概述

本系统是基于改进U-Net深度学习模型的病理图像肿瘤区域分割平台的前端部分。系统提供完整的病理图像处理流程，包括图像上传、预处理、肿瘤区域分割、结果可视化和批量处理等功能。

### 🎯 项目特点

- **现代化前端架构**：采用Vue 3 + TypeScript + Vite技术栈
- **响应式设计**：适配桌面、平板、移动设备
- **美观的用户界面**：基于Element Plus组件库，提供良好的用户体验
- **完整的API接口**：为后端预留完整的RESTful API接口定义
- **模块化设计**：清晰的代码结构和状态管理

## 🚀 技术栈

### 核心框架
- **Vue 3** - 渐进式JavaScript框架
- **TypeScript** - 类型安全的JavaScript超集
- **Vite** - 下一代前端构建工具

### UI组件库
- **Element Plus** - 基于Vue 3的桌面端组件库
- **@element-plus/icons-vue** - Element Plus图标库

### 状态管理与路由
- **Pinia** - Vue官方推荐的状态管理库
- **Vue Router** - Vue官方路由管理器

### 网络请求
- **Axios** - 基于Promise的HTTP客户端

### 开发工具
- **ESLint** - 代码质量检查
- **Prettier** - 代码格式化

## 📁 项目结构

```
frontend/
├── src/
│   ├── api/                    # API接口定义
│   │   ├── auth.ts            # 用户认证接口
│   │   ├── image.ts           # 图像处理接口
│   │   ├── model.ts           # 模型管理接口
│   │   └── system.ts          # 系统管理接口
│   ├── assets/                # 静态资源
│   ├── components/            # 可复用组件
│   ├── composables/           # 组合式函数
│   ├── layouts/               # 布局组件
│   │   └── MainLayout.vue     # 主布局组件
│   ├── router/                # 路由配置
│   │   └── index.ts           # 路由定义
│   ├── stores/                # Pinia状态管理
│   │   ├── auth.ts            # 认证状态管理
│   │   └── app.ts             # 应用状态管理
│   ├── styles/                # 样式文件
│   │   └── style.css          # 全局样式
│   ├── types/                 # TypeScript类型定义
│   ├── utils/                 # 工具函数
│   ├── views/                 # 页面组件
│   │   ├── LoginPage.vue      # 登录页面
│   │   ├── HomePage.vue       # 首页仪表板
│   │   ├── UploadPage.vue     # 图像上传页面
│   │   ├── VisualizationPage.vue # 分割可视化页面
│   │   ├── BatchPage.vue      # 批量处理页面
│   │   ├── ModelManagementPage.vue # 模型管理页面
│   │   ├── SystemLogsPage.vue # 系统日志页面
│   │   └── ConfigurationPage.vue # 系统配置页面
│   ├── App.vue                # 根组件
│   └── main.ts                # 应用入口
├── index.html                 # HTML入口文件
├── package.json               # 项目依赖
├── vite.config.ts             # Vite配置
└── tsconfig.json              # TypeScript配置
```

## 🔧 功能模块

### 1. 用户认证模块
- **双角色系统**：管理员和普通用户
- **登录/注销**：基于JWT的认证机制
- **权限控制**：路由守卫保护管理页面

### 2. 图像上传与预览模块
- **拖拽上传**：支持.svs, .tif, .png等病理图像格式
- **文件校验**：格式检查、大小限制(100MB)
- **图像预览**：缩略图网格展示
- **数据集加载**：快速加载公开数据集(Camelyon16)

### 3. 分割可视化模块
- **叠加显示**：原始图像与肿瘤掩码叠加
- **透明度调节**：实时控制掩码透明度
- **多视图模式**：叠加视图、对比视图、仅掩码视图
- **性能指标**：Dice系数、IoU、精确率、召回率显示

### 4. 批量处理模块
- **批量上传**：同时处理多个图像文件
- **进度监控**：实时显示处理进度和状态
- **结果网格**：缩略图展示所有处理结果
- **统计摘要**：处理时间、平均Dice系数等统计信息

### 5. 管理模块（管理员专享）
- **模型管理**：模型版本切换、上传、删除
- **系统日志**：查看操作记录和系统日志
- **系统配置**：GPU/CPU选择、预处理选项配置

## 📡 API接口说明

### 认证接口 (`src/api/auth.ts`)
- `login(username, password)` - 用户登录
- `logout()` - 用户登出
- `checkAuth()` - 检查认证状态

### 图像处理接口 (`src/api/image.ts`)
- `uploadImage(file)` - 上传单个图像
- `uploadBatchImages(files)` - 批量上传图像
- `runSegmentation(imageId)` - 运行图像分割
- `runBatchSegmentation(imageIds)` - 批量运行分割
- `exportToPdf(imageId)` - 导出为PDF
- `exportToZip(imageIds)` - 导出为ZIP包

### 模型管理接口 (`src/api/model.ts`)
- `getModels()` - 获取模型列表
- `switchModel(modelId)` - 切换当前模型
- `uploadModel(file, metadata)` - 上传新模型
- `deleteModel(modelId)` - 删除模型

### 系统管理接口 (`src/api/system.ts`)
- `getSystemLogs(page, limit)` - 获取系统日志
- `clearCache()` - 清空缓存
- `getSystemConfig()` - 获取系统配置
- `updateSystemConfig(config)` - 更新系统配置

## 🛠️ 安装与使用

### 环境要求
- Node.js >= 16.0.0
- npm >= 7.0.0

### 安装步骤

```bash
# 1. 克隆项目
git clone <repository-url>
cd frontend

# 2. 安装依赖
npm install

# 3. 启动开发服务器
npm run dev

# 4. 构建生产版本
npm run build

# 5. 预览生产版本
npm run preview
```

### 开发命令

```bash
# 启动开发服务器（热重载）
npm run dev

# 构建生产版本
npm run build

# 预览生产构建
npm run preview

# 代码格式检查
npm run lint

# 类型检查
npm run type-check
```

## 🔗 与后端集成

### API配置
修改 `src/api/` 目录下各文件的 `baseURL`：
```typescript
const api = axios.create({
  baseURL: 'http://localhost:5000/api', // 改为实际后端地址
  timeout: 10000
})
```

### 跨域配置
开发环境下，在 `vite.config.ts` 中配置代理：
```typescript
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:5000',
        changeOrigin: true
      }
    }
  }
})
```

### 认证机制
- 当前使用JWT token认证
- Token存储在localStorage中
- 每个API请求自动携带Authorization头部

## 🎨 设计规范

### 颜色方案
- **主色调**：`#409eff` (Element Plus蓝色)
- **成功色**：`#67c23a`
- **警告色**：`#e6a23c`
- **错误色**：`#f56c6c`

### 响应式断点
- **xs**：< 768px (移动设备)
- **sm**：≥ 768px (平板)
- **md**：≥ 992px (小桌面)
- **lg**：≥ 1200px (桌面)
- **xl**：≥ 1920px (大桌面)

## 📱 页面截图

### 登录页面
- 渐变背景登录表单
- 管理员/普通用户角色选择

### 首页仪表板
- 系统状态概览
- 快速操作卡片
- 最近活动时间线

### 图像上传页面
- 拖拽上传区域
- 文件预览网格
- 数据集快速加载

### 分割可视化页面
- 图像与掩码叠加显示
- 透明度调节滑块
- 性能指标卡片

### 批量处理页面
- 批量处理控制面板
- 进度监控
- 结果缩略图网格

## 🤝 贡献指南

1. Fork本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

## 📄 许可证

本项目仅供毕业设计使用，保留所有权利。

## 📞 联系信息

如有问题或建议，请联系项目负责人。

---

**毕业设计项目** - 基于改进U-Net的病理图像肿瘤区域分割系统
