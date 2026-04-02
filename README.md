# 基于病理图像的肿瘤区域分割系统

## 项目简介
本项目是一个面向病理图像肿瘤区域分割的前后端一体化系统，覆盖图像上传、预处理、分割推理、指标展示、批量处理、模型管理与结果导出等流程。

当前版本已经支持：
- 病理图像批量上传、文件夹导入与历史样本管理
- 图像预处理、切片生成、掩码配对与数据集切分
- U-Net 模型训练、权重落库与后端自动启用
- 单张分割、批量分割、Dice/IoU/Precision/Recall 指标计算
- 结果可视化、PDF/ZIP 导出
- 本地账号登录、模型切换、系统配置与日志查看

## 技术栈
- 前端：Vue 3 + TypeScript + Vite + Element Plus + Pinia
- 后端：FastAPI + Pillow + PyTorch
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
│  ├─ image/                 # UNet 训练图像
│  └─ label/                 # UNet 训练标签（.pt）
└─ imageSegmentation/
   └─ data/
      ├─ main.py             # FastAPI 后端入口
      ├─ authManager.py
      ├─ dataLoader.py
      ├─ preprocessor.py
      ├─ unet.py             # UNet 训练脚本
      ├─ unet_runtime.py     # UNet 推理运行时
      ├─ requirements.txt
      └─ data/
         ├─ images/          # 已上传原图
         ├─ masks/           # 手工掩码与预测掩码
         ├─ processed/       # 叠加图与预处理结果
         ├─ patches/         # 切片结果
         ├─ indexes/         # 数据集切分索引
         ├─ exports/         # PDF / ZIP 导出结果
         ├─ models/          # 后端启用的模型权重
         └─ datasets/
            └─ unet/
               ├─ image/
               └─ label/
```

## 已实现功能

### 1. 数据采集与样本管理
- 支持上传格式：`.svs`、`.tif`、`.tiff`、`.png`、`.jpg`、`.jpeg`
- 扩展名校验与文件内容校验
- 支持拖拽上传、批量上传、文件夹导入
- 支持预置数据集加载
- 支持历史样本列表查看
- 支持按样本单独删除历史数据及其分割结果

### 2. 预处理与数据组织
- 原图、掩码、预测结果、叠加图分目录存储
- 支持白平衡、颜色归一化、增强与按需切片
- 支持手动上传掩码并与指定图像绑定
- 支持生成 train / val / test 数据集切分结果

### 3. 模型训练与推理
- 已集成 UNet 训练脚本
- 训练完成后自动将最佳权重保存到后端模型目录
- 自动更新后端配置并将新权重设为当前激活模型
- 分割接口优先使用 UNet，异常时自动回退到阈值分割，保证服务可用

### 4. 结果可视化与批量处理
- 可视化页面支持查看原图与分割叠加图
- 右侧指标区显示 Dice、IoU、Precision、Recall
- 指标结果会随样本保存，刷新后仍可查看历史结果
- 批量处理页面支持查看全部历史样本并统一批处理

### 5. 系统管理
- 本地登录与角色权限控制
- 管理员可上传、切换、删除模型
- 支持系统日志查看、缓存清理与系统配置更新

## 主要接口

### 认证
- `POST /api/login`
- `POST /api/logout`
- `GET /api/auth/check`

### 图像与数据集
- `POST /api/upload/batch`
- `POST /api/upload/folder`
- `GET /api/images`
- `POST /api/images/delete`
- `GET /api/datasets/{dataset_name}`
- `POST /api/datasets/load`
- `POST /api/masks/upload`
- `POST /api/dataset/split`

### 分割与导出
- `POST /api/segment`
- `POST /api/export/pdf`
- `POST /api/export/zip`

### 模型与系统
- `GET /api/models`
- `POST /api/models/upload`
- `POST /api/models/switch`
- `POST /api/models/delete`
- `GET /api/logs`
- `POST /api/cache/clear`
- `GET /api/config`
- `PUT /api/config`

## 快速开始

### 1. 启动后端
```bash
cd imageSegmentation/data
python -m pip install -r requirements.txt
python main.py
```

默认地址：
- `http://localhost:5000`

### 2. 启动前端
```bash
cd frontend
npm install
npm run dev
```

默认前端请求地址：
- `http://localhost:5000/api`

### 3. 训练 UNet 模型
训练脚本默认读取根目录训练集：
- `data/image`
- `data/label`

执行示例：
```bash
python imageSegmentation/data/unet.py --epochs 20 --batch-size 8
```

训练完成后会自动：
- 生成最佳权重到 `imageSegmentation/data/data/models/best_model_vahadane.pth`
- 生成训练摘要到 `imageSegmentation/data/data/models/training_summary.json`
- 更新 `system_config.json` 和 `model_meta.json`

### 4. 默认账号
- 管理员：`admin / admin`
- 普通用户：`user / user`

## 本地存储说明
本项目当前使用本地文件夹存储数据，不依赖云存储或对象存储服务。

主要存储位置如下：
- 上传后的原图：`imageSegmentation/data/data/images/`
- 上传的手工掩码与由 `.pt` 转换后的掩码：`imageSegmentation/data/data/masks/`
- 分割叠加图与预处理结果：`imageSegmentation/data/data/processed/`
- 切片结果：`imageSegmentation/data/data/patches/`
- 数据集切分索引：`imageSegmentation/data/data/indexes/`
- 导出文件：`imageSegmentation/data/data/exports/`
- 模型权重：`imageSegmentation/data/data/models/`
- 样本索引与元数据：`imageSegmentation/data/data/storage_index.json`
- 系统配置：`imageSegmentation/data/data/system_config.json`
- 当前激活模型信息：`imageSegmentation/data/data/model_meta.json`

训练数据默认位于项目根目录：
- 训练图像：`data/image/`
- 训练标签：`data/label/`

说明：
- 上传 `.pt` 掩码时，后端会先将张量掩码转换为 PNG，再保存到 `imageSegmentation/data/data/masks/`
- 删除样本时，会同步清理该样本对应的原图、掩码、预测结果和相关预处理文件

## 当前训练状态
当前仓库内已经完成一版 UNet 训练接入，训练产物默认放置在：
- `imageSegmentation/data/data/models/best_model_vahadane.pth`

训练摘要位置：
- `imageSegmentation/data/data/models/training_summary.json`

## 说明
- 当前版本适合演示上传、分割、批量处理、模型切换和结果展示的完整闭环
- 如果后续需要继续提升精度，可以继续增加训练轮数、做更严格的数据划分，或引入更强的数据增强与损失函数策略
