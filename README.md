# 基于病理图像的肿瘤区域分割系统

## 项目简介
本项目是一个病理图像分割平台，包含前端可视化界面与后端数据处理服务，支持从图像采集到结果导出的完整流程。

当前版本重点完成：
- 数据采集与结构化存储
- 预处理流水线与数据切分
- 推理评估与结果可视化
- 用户权限与系统管理

说明：深度学习模型训练核心（如改进 U-Net + CBAM 的正式训练代码）后续接入；本版本已预留接口与流程位。

## 技术栈
- 前端：Vue 3 + TypeScript + Vite + Element Plus + Pinia
- 后端：FastAPI + Pillow
- 认证：本地账号 + Bearer Token（无外网依赖）

## 目录结构
```text
.
├─ frontend/
│  ├─ src/
│  │  ├─ api/
│  │  ├─ layouts/
│  │  ├─ router/
│  │  ├─ stores/
│  │  └─ views/
│  └─ package.json
└─ imageSegmentation/
   └─ data/
      ├─ main.py
      ├─ authManager.py
      ├─ dataLoader.py
      ├─ preprocessor.py
      ├─ modelUnet.py
      ├─ trainer.py
      ├─ requirements.txt
      └─ data/
         ├─ images/
         ├─ masks/
         ├─ processed/
         ├─ patches/
         ├─ indexes/
         └─ exports/
```

## 已实现功能

### 1. 数据采集模块
- 支持上传格式：`.svs/.tif/.tiff/.png/.jpg/.jpeg`
- 扩展名校验 + 文件头魔数校验，自动过滤非图像文件
- 支持批量上传、文件夹导入
- 支持 Camelyon16 预配置路径快速加载
- 支持手动上传医生掩码并按 `imageId` 绑定

### 2. 数据存储与处理模块
- 原图与掩码结构化存储：`data/images`、`data/masks`
- 预处理流水线：
  - 自动白平衡
  - 颜色归一化（当前为 Macenko-like 工程替代实现）
  - 训练增强（旋转/翻转/亮度扰动）
  - WSI/大图按需切片为固定尺寸 patch（默认 512）
- 数据集自动切分（8:1:1）并输出索引文件（train/val/test）

### 3. 数据分析模块（本阶段）
- 已实现推理链路接口与评估流程
- 当前默认推理为工程基线算法（阈值分割），用于打通流程
- 自动计算指标：Dice、IoU、Precision、Recall
- 训练主干（Dice Loss + BCE、Adam、训练日志等）已预留后续接入位

### 4. 可视化模块
- 前端展示原图与叠加图（红色半透明覆盖）
- 支持滑动条调节掩码透明度
- 展示当前图像指标（Dice/IoU/Precision/Recall）
- 批量处理生成缩略图网格
- 支持导出 PDF 与 ZIP

### 5. 用户与系统管理模块
- 本地登录与角色区分（管理员/普通用户）
- 管理员能力：
  - 模型版本切换
  - 系统日志查看
  - 清空缓存
  - 系统配置修改（模型路径、GPU/CPU、上传上限、预处理开关）
- 普通用户能力：上传图像、运行分割、查看/导出结果

## API 概览

### 认证
- `POST /api/login`
- `POST /api/logout`
- `GET /api/auth/check`

### 数据采集与处理
- `POST /api/upload/batch`
- `POST /api/upload/folder`
- `GET /api/images`
- `GET /api/datasets/{dataset_name}`
- `POST /api/datasets/load`
- `POST /api/masks/upload`
- `POST /api/dataset/split`

### 推理与导出
- `POST /api/segment`
- `POST /api/export/pdf`
- `POST /api/export/zip`

### 管理
- `GET /api/models`
- `POST /api/models/switch`
- `GET /api/logs`
- `POST /api/cache/clear`
- `GET /api/config`
- `PUT /api/config`

## 快速开始

### 1) 启动后端
```bash
cd imageSegmentation/data
python -m pip install -r requirements.txt
python main.py
```
默认地址：`http://localhost:5000`

可选环境变量：
- `PUBLIC_API_BASE`：后端对外文件 URL 前缀（默认 `http://localhost:5000`）
- `CAMELYON16_TRAIN_PATH`：Camelyon16 训练集路径

### 2) 启动前端
```bash
cd frontend
npm install
npm run dev
```
前端默认请求：`http://localhost:5000/api`

可选环境变量：
- `VITE_API_BASE_URL`

## 默认账号
- 管理员：`admin / admin`
- 普通用户：`user / user`

## 当前里程碑说明
- 已可用于毕业设计阶段演示与流程验收
- 模型训练核心将在后续版本接入（不影响当前系统功能联调与页面演示）
