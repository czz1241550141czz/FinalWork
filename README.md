# 基于改进U-Net的病理图像肿瘤区域分割系统

## 📋 项目简介

本系统是一个完整的病理图像肿瘤区域分割平台，采用改进的U-Net深度学习模型，实现从病理图像上传到肿瘤区域分割、结果可视化的全流程处理。系统包含完整的前后端架构，支持单张图像处理和批量处理，提供专业的医学图像分析功能。

### 🎯 核心功能

1. **病理图像上传**：支持.svs、.tif、.png等多种病理图像格式
2. **图像预处理**：自动白平衡、颜色归一化、图像增强
3. **肿瘤区域分割**：基于改进U-Net模型的精准分割
4. **结果可视化**：叠加显示、透明度调节、性能指标展示
5. **批量处理**：多图像并行处理，结果网格展示
6. **用户管理**：管理员/普通用户双角色系统
7. **模型管理**：模型版本切换、训练、上传
8. **系统监控**：日志查看、系统配置、性能监控

## 🏗️ 系统架构

### 前端架构 (frontend/)
```
基于现代Web技术栈：
- Vue 3 + TypeScript + Vite
- Element Plus UI组件库
- Pinia状态管理
- Vue Router路由管理
- Axios HTTP客户端
```

### 后端架构 (imageSegmentation/data/)
```
基于Python深度学习框架：
- 改进U-Net模型 (PyTorch/TensorFlow)
- 图像预处理流水线
- RESTful API接口
- 数据管理模块
```

## 📁 项目结构

```
.
├── frontend/                    # 前端项目
│   ├── src/
│   │   ├── api/               # RESTful API接口定义
│   │   ├── components/        # 可复用组件
│   │   ├── layouts/          # 布局组件
│   │   ├── router/           # 路由配置
│   │   ├── stores/           # 状态管理
│   │   ├── views/            # 页面组件
│   │   └── main.ts           # 应用入口
│   ├── package.json          # 依赖配置
│   ├── vite.config.ts        # 构建配置
│   └── README.md             # 前端详细文档
│
├── imageSegmentation/         # 后端项目
│   └── data/
│       ├── main.py           # 后端主程序
│       ├── authManager.py    # 认证管理
│       ├── dataLoader.py     # 数据加载
│       ├── modelUnet.py      # U-Net模型
│       ├── preprocessor.py   # 图像预处理
│       ├── trainer.py        # 模型训练
│       ├── README.txt        # 后端说明
│       ├── image/            # 图像存储
│       └── masks/            # 掩码存储
│
└── README.md                 # 项目总说明（本文档）
```

## 🚀 快速开始

### 前端运行

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build
```

### 后端运行

```bash
# 进入后端目录
cd imageSegmentation/data

# 安装Python依赖（根据requirements.txt）
pip install -r requirements.txt

# 启动后端服务器
python main.py
```

### 默认账户

- **管理员**：admin / admin
- **普通用户**：user / user

## 🔧 技术特点

### 前端特点
1. **现代化技术栈**：Vue 3 Composition API + TypeScript
2. **响应式设计**：适配各种屏幕尺寸
3. **用户体验优化**：拖拽上传、实时预览、交互式可视化
4. **模块化架构**：清晰的组件结构和状态管理
5. **完整API接口**：为后端预留完整的RESTful接口定义

### 后端特点
1. **改进U-Net模型**：集成CBAM注意力模块，提升分割精度
2. **专业预处理**：医学图像专用的颜色归一化和增强
3. **高效处理**：支持GPU加速，批量处理优化
4. **可扩展架构**：模块化设计，便于功能扩展

## 📡 API接口

系统提供完整的RESTful API接口，包括：

### 认证接口
- `POST /api/login` - 用户登录
- `POST /api/logout` - 用户登出

### 图像处理接口
- `POST /api/upload` - 上传图像
- `POST /api/segment` - 执行分割
- `GET /api/results/:id` - 获取结果
- `POST /api/export` - 导出结果

### 管理接口
- `GET /api/models` - 获取模型列表
- `POST /api/models/switch` - 切换模型
- `GET /api/logs` - 获取系统日志
- `PUT /api/config` - 更新系统配置

## 🎨 用户界面

### 登录页面
- 渐变背景设计
- 双角色登录选项
- 响应式布局

### 主仪表板
- 系统状态概览
- 快速操作卡片
- 最近活动时间线

### 图像上传页面
- 拖拽上传支持
- 实时预览网格
- 数据集快速加载

### 分割可视化页面
- 图像与掩码叠加
- 透明度实时调节
- 性能指标展示

### 批量处理页面
- 批量上传控制
- 处理进度监控
- 结果缩略图网格

### 管理页面（管理员）
- 模型版本管理
- 系统日志查看
- 系统配置调整

## 📊 性能指标

系统提供详细的分割性能评估：

1. **Dice系数** (Dice Coefficient)：衡量分割重叠度
2. **IoU** (Intersection over Union)：交并比
3. **精确率** (Precision)：预测为正例中真实为正例的比例
4. **召回率** (Recall)：真实为正例中被预测为正例的比例
5. **处理时间**：单张/批量图像处理耗时

## 🔗 前后端集成

### API配置
前端API基础URL配置在 `frontend/src/api/` 各文件中：
```typescript
const api = axios.create({
  baseURL: 'http://localhost:5000/api', // 后端地址
  timeout: 10000
})
```

### 跨域处理
开发环境下配置Vite代理：
```typescript
// vite.config.ts
server: {
  proxy: {
    '/api': {
      target: 'http://localhost:5000',
      changeOrigin: true
    }
  }
}
```

### 数据格式
- **图像上传**：multipart/form-data
- **API响应**：统一JSON格式
- **认证**：JWT token

## 📝 开发指南

### 前端开发
1. 遵循Vue 3 Composition API规范
2. 使用TypeScript类型定义
3. 组件按功能模块组织
4. 状态使用Pinia集中管理

### 后端开发
1. 完善现有Python模块功能
2. 实现RESTful API接口
3. 优化图像处理性能
4. 添加模型训练功能

### 代码规范
- 前端：ESLint + Prettier
- 后端：遵循PEP 8规范
- 提交信息：使用约定式提交

## 🤝 贡献指南

1. Fork项目仓库
2. 创建功能分支 (`git checkout -b feature/新功能`)
3. 提交更改 (`git commit -m '添加新功能'`)
4. 推送分支 (`git push origin feature/新功能`)
5. 创建Pull Request

## 📄 许可证

本项目为毕业设计项目，保留所有权利。

## 📞 联系信息

项目负责人：[姓名]
联系方式：[邮箱/电话]

---

**毕业设计项目** - 基于改进U-Net的病理图像肿瘤区域分割系统设计与实现