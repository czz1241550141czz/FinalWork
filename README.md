# 基于病理图像的肿瘤区域分割系统

## 项目简介
本项目是一个病理图像分割平台，包含前端可视化界面与后端服务，支持从图像采集到结果导出的完整流程。

当前版本已完成：
- 数据采集与结构化存储
- 预处理流水线与数据切分
- 分割推理、指标计算与结果导出
- 用户权限与系统管理
- U-Net 推理接入（带阈值分割自动回退）

说明：模型精度优化与训练策略迭代仍可继续进行，但不影响当前前后端联调与演示。

## 技术栈
- 前端：Vue 3 + TypeScript + Vite + Element Plus + Pinia
- 后端：FastAPI + Pillow + PyTorch（用于 U-Net 推理）
- 认证：本地账号 + Bearer Token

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
├─ data/
│  ├─ image/
│  └─ label/
└─ imageSegmentation/
   └─ data/
      ├─ main.py
      ├─ authManager.py
      ├─ dataLoader.py
      ├─ preprocessor.py
      ├─ unet.py
      ├─ unet_runtime.py
      ├─ requirements.txt
      └─ data/
         ├─ images/
         ├─ masks/
         ├─ processed/
         ├─ patches/
         ├─ indexes/
         ├─ exports/
         ├─ models/
         └─ datasets/
            └─ unet/
               ├─ image/
               └─ label/
```

## 已实现功能

### 1. 数据采集模块
- 支持上传格式：`.svs/.tif/.tiff/.png/.jpg/.jpeg`
- 扩展名校验 + 文件头魔数校验
- 支持批量上传、文件夹导入
- 支持预置数据集加载（Camelyon16、UNetLocal）
- 支持手动上传掩码并按 `imageId` 绑定

### 2. 预处理与数据模块
- 原图与掩码结构化存储：`data/images`、`data/masks`
- 预处理流水线：
  - 自动白平衡
  - 颜色归一化（Macenko-like 工程实现）
  - 增强（旋转/翻转/亮度扰动）
  - 按需切片（默认 512）
- 支持数据集切分（train/val/test）

### 3. 推理与评估模块
- `/api/segment` 已接入 U-Net 推理
- 当权重不可用或推理异常时，自动回退阈值分割（服务不中断）
- 自动计算指标：Dice、IoU、Precision、Recall

### 4. 可视化与导出模块
- 前端展示原图、掩码、叠加图
- 支持透明度调节与指标展示
- 支持导出 PDF 与 ZIP

### 5. 用户与系统管理模块
- 本地登录与角色权限（管理员/普通用户）
- 管理员能力：
  - 模型列表、模型上传、模型切换、模型删除
  - 系统日志查看
  - 清空缓存
  - 系统配置读取/更新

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
- `POST /api/models/upload`
- `POST /api/models/switch`
- `POST /api/models/delete`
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
- `PUBLIC_API_BASE`：后端文件访问前缀，默认 `http://localhost:5000`
- `CAMELYON16_TRAIN_PATH`：Camelyon16 数据路径
- `UNET_LOCAL_IMAGE_PATH`：本地 U-Net 图像数据路径（默认使用 `data/datasets/unet/image`）

### 2) 准备 U-Net 权重（重要）
将可用的 `.pth` 文件放入：
`imageSegmentation/data/data/models/`

说明：
- 若配置中的 `unetWeightsPath/defaultModelPath` 可用，分割优先走 U-Net
- 若权重缺失或加载失败，系统自动回退阈值分割

### 3) 启动前端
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

## 当前状态
- 前后端已可联调与演示
- U-Net 推理链路已接入，等待/依赖可用权重文件完成真实模型预测
