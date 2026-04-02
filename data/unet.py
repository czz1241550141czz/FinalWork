import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
# import albumentations as A
from torchvision import transforms as T
# from albumentations.pytorch import ToTensorV2
import cv2
import os
import numpy as np
from tqdm import tqdm
import matplotlib.pyplot as plt
from torch.cuda.amp import autocast, GradScaler
from sklearn.model_selection import train_test_split
from PIL import Image
import torch.nn.functional as F

# --------------------------
# 配置参数 (可抽离为config.yaml)
# --------------------------
class Config:

    """
    配置类，用于存储和管理项目的各种配置参数
    包括数据路径、训练参数和模型保存路径等
    """
    # 数据路径配置
    image_dir = 'image'    # 图像数据所在的目录路径
    label_dir = 'label'    # 标签数据所在的目录路径
    
    # 训练参数配置
    batch_size = 64    # 4，8，10
    lr = 1e-4     # 1e-3， 1e-5
    epochs = 50   #  30, 60
    img_size = 256
    
    # 模型保存
    save_path = 'best_model_vahadane.pth'  # 
    
config = Config()

# --------------------------
# 数据增强 & 预处理
# --------------------------
train_transform = T.Compose([
    T.Resize((config.img_size, config.img_size)),  # 调整图像大小到指定尺寸
    T.RandomHorizontalFlip(p=0.5),  # 随机水平翻转
    T.RandomVerticalFlip(p=0.5),  # 随机垂直翻转
    T.RandomRotation(10),  # 随机旋转图像，角度在[-10, 10]之间
    T.ColorJitter(brightness=0.2, contrast=0.2),  # 随机改变图像的亮度和对比度
    T.ToTensor(),  # 将PIL图像或者numpy.ndarray转为tensor
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])  # 图像标准化
])

val_transform = T.Compose([
    T.Resize((config.img_size, config.img_size)),  # 调整图像大小
    T.ToTensor(),  # 将PIL图像或者numpy.ndarray转为tensor
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])  # 图像标准化
])


# --------------------------
# 数据集类
# --------------------------
class MedicalDataset(Dataset):
    """
    用于加载医学图像数据集的自定义类
    """
    def __init__(self, image_paths, label_paths, transform=None):
        """
        初始化方法
        参数:
            image_paths (list): 图像路径列表
            label_paths (list): 标签路径列表
            transform (callable): 用于数据增强的变换方法
        """
        self.image_paths = image_paths  # 存储图像路径
        self.label_paths = label_paths  # 存储标签路径
        self.transform = transform  # 数据增强/预处理操作
        
    def __len__(self):
        """
        返回数据集的长度
        """
        return len(self.image_paths)
    
    def __getitem__(self, idx):
        """
        获取指定索引处的图像和标签
        参数:
            idx (int): 索引位置
        返回:
            (tensor, tensor): 图像和标签
        """
        image = Image.open(self.image_paths[idx]).convert('RGB')  # 使用PIL读取图像并转换为RGB格式
        label = torch.load(self.label_paths[idx])  # 使用torch读取标签
        
        if self.transform:
            # 对图像进行数据增强和预处理
            image = self.transform(image)
        
        # 标签无需进一步的预处理（这里假设标签已经是tensor形式）
        return image, label.unsqueeze(0).float()  # 返回图像和标签，标签增加一个维度以适应网络

# --------------------------
# 模型定义
# --------------------------
class DoubleConv(nn.Module):
    """(Conv2d → InstanceNorm → LeakyReLU) × 2"""
    def __init__(self, in_channels, out_channels):

        # 初始化函数，接收输入通道数和输出通道数作为参数
        super().__init__()  # 调用父类的初始化方法
        # 定义一个双层卷积序列，包含两个卷积层，每个卷积层后都接有实例归一化和激活函数
        self.double_conv = nn.Sequential(
            # 第一个卷积层：输入通道为in_channels，输出通道为out_channels，卷积核大小为3x3，填充为1
            nn.Conv2d(in_channels, out_channels, 3, padding=1),
            # 实例归一化层，对out_channels通道进行归一化
            nn.InstanceNorm2d(out_channels),
            # LeakyReLU激活函数，负斜率为0.01，inplace=True表示直接修改输入数据以节省内存
            nn.LeakyReLU(0.01, inplace=True),
            # 第二个卷积层：输入通道为out_channels，输出通道为out_channels，卷积核大小为3x3，填充为1
            nn.Conv2d(out_channels, out_channels, 3, padding=1),
            # 实例归一化层，对out_channels通道进行归一化
            nn.InstanceNorm2d(out_channels),
            # LeakyReLU激活函数，负斜率为0.01，inplace=True表示直接修改输入数据以节省内存
            nn.LeakyReLU(0.01, inplace=True)
        )
    
    def forward(self, x):

        # 定义前向传播函数
        # 输入参数x: 输入数据张量
        # 返回值: 经过双层卷积处理后的输出张量
        return self.double_conv(x)  # 调用模型中定义的双层卷积层处理输入数据

class EnhancedUNet(nn.Module):
    def __init__(self, in_channels=3):

        """
        初始化函数，用于构建U-Net模型的架构
        参数:
            in_channels (int): 输入图像的通道数，默认为3（RGB图像）
        """
        super().__init__()  # 调用父类的初始化方法，继承父类的属性和方法
        # 编码器部分：通过连续的卷积操作逐步提取特征并减少空间维度
        self.enc1 = DoubleConv(in_channels, 32)  # 第一层编码器，输入通道为in_channels，输出通道为32
        self.enc2 = DoubleConv(32, 64)          # 第二层编码器，输入通道为32，输出通道为64
        self.enc3 = DoubleConv(64, 128)         # 第三层编码器，输入通道为64，输出通道为128
        self.enc4 = DoubleConv(128, 256)        # 第四层编码器，输入通道为128，输出通道为256
        self.pool = nn.MaxPool2d(2)             # 最大池化层，将特征图尺寸减半
        
        # 解码器部分：通过上采样和跳跃连接逐步恢复空间维度并融合特征
        self.up3 = nn.ConvTranspose2d(256, 128, 2, 2)  # 上采样层，将256通道特征图上采样到128通道
        self.dec3 = DoubleConv(256, 128)               # 解码器第三层，融合上采样和编码器特征
        self.up2 = nn.ConvTranspose2d(128, 64, 2, 2)   # 上采样层，将128通道特征图上采样到64通道
        self.dec2 = DoubleConv(128, 64)                # 解码器第二层，融合上采样和编码器特征
        self.up1 = nn.ConvTranspose2d(64, 32, 2, 2)    # 上采样层，将64通道特征图上采样到32通道
        self.dec1 = DoubleConv(64, 32)                 # 解码器第一层，融合上采样和编码器特征
        
        # 输出层：将最终特征图映射到目标通道数（这里为1，适用于二分类任务）
        self.out_conv = nn.Conv2d(32, 1, 1)
        
    def forward(self, x):
        # 编码
        e1 = self.enc1(x)       # 256
        e2 = self.enc2(self.pool(e1))  # 128
        e3 = self.enc3(self.pool(e2))  # 64
        e4 = self.enc4(self.pool(e3))  # 32
        
        # 解码
        d3 = self.up3(e4)
        d3 = torch.cat([d3, e3], dim=1)
        d3 = self.dec3(d3)
        
        d2 = self.up2(d3)
        d2 = torch.cat([d2, e2], dim=1)
        d2 = self.dec2(d2)
        
        d1 = self.up1(d2)
        d1 = torch.cat([d1, e1], dim=1)
        d1 = self.dec1(d1)
        
        return torch.sigmoid(self.out_conv(d1))
        # return self.out_conv(d1)

# --------------------------
# 损失函数 & 指标
# --------------------------
class DiceBCELoss(nn.Module):
    def __init__(self, smooth=1.):
        """
        初始化函数，设置平滑参数
        参数:
            smooth (float): 用于防止除以0的小数值，默认为1.0
        """
        super().__init__()  # 调用父类的初始化方法
        self.smooth = smooth  # 保存平滑参数，用于后续计算中防止除以0的情况
        
    def forward(self, y_pred, y_true):
        # 输入可能是logits（如果模型未输出sigmoid），需安全处理
        if not torch.all((y_pred >= 0) & (y_pred <= 1)):  # 检查是否已经是概率
            y_prob = torch.sigmoid(y_pred)  # 如果是logits则转换
        else:
            y_prob = y_pred  # 直接使用概率值
        
        # BCE计算（兼容两种输入）
        bce = F.binary_cross_entropy(y_prob, y_true)
        
        # Dice计算（始终用概率）
        y_prob = y_prob.view(-1)
        y_true = y_true.view(-1)
        intersection = (y_prob * y_true).sum()
        dice = 1 - (2.*intersection + self.smooth) / (y_prob.sum() + y_true.sum() + self.smooth)
        
        return bce + dice

def dice_coeff(y_pred, y_true, smooth=1.):
    y_pred = (y_pred > 0.5).float()
    intersection = (y_pred * y_true).sum()
    return (2.*intersection + smooth)/(y_pred.sum() + y_true.sum() + smooth)

# --------------------------
# 训练流程
# --------------------------
def train_model():

    """
    训练深度学习模型的完整流程
    包括模型初始化、数据准备、训练循环和模型保存
    """
    # 初始化设备和模型
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')  # 检测并设置使用GPU或CPU
    model = EnhancedUNet().to(device)  # 将模型移动到指定设备
    criterion = DiceBCELoss()  # 定义损失函数（Dice损失和二元交叉熵的组合）
    optimizer = optim.Adam(model.parameters(), lr=config.lr)  # 定义优化器（Adam）
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, 'min', patience=3)  # 学习率调度器
    scaler = GradScaler()  # 用于混合精度训练的缩放器
    
    # 数据准备阶段
    # 获取并排序所有图像和标签的路径
    all_image_paths = [os.path.join(config.image_dir, f) for f in sorted(os.listdir(config.image_dir))]
    all_label_paths = [os.path.join(config.label_dir, f) for f in sorted(os.listdir(config.label_dir))]
    
    # 划分训练集和验证集（80%训练，20%验证）
    train_img, val_img, train_lbl, val_lbl = train_test_split(
        all_image_paths, all_label_paths, test_size=0.2, random_state=42)  #0.3
    
    train_set = MedicalDataset(train_img, train_lbl, train_transform)
    val_set = MedicalDataset(val_img, val_lbl, val_transform)
    
    train_loader = DataLoader(train_set, batch_size=config.batch_size, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=config.batch_size)
    
    # 训练循环
    best_dice = 0.0
    for epoch in range(config.epochs):
        model.train()
        epoch_loss = 0.0
        
        # 训练阶段
        for images, labels in tqdm(train_loader, desc=f'Epoch {epoch+1}/{config.epochs}'):
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            
            # with autocast():
            outputs = model(images)
            loss = criterion(outputs, labels)
            
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            
            epoch_loss += loss.item()
        
        # 验证阶段
        val_dice = evaluate(model, val_loader, device)
        scheduler.step(epoch_loss/len(train_loader))
        
        # 保存最佳模型
        if val_dice > best_dice:
            best_dice = val_dice
            torch.save(model.state_dict(), config.save_path)
            print(f'save best model at {epoch+1}')
        
        print(f'Epoch {epoch+1} | Loss: {epoch_loss/len(train_loader):.4f} | Val Dice: {val_dice:.4f}')

def evaluate(model, dataloader, device):
    model.eval()
    dice_score = 0.0
    
    with torch.no_grad():
        for images, labels in dataloader:
            images, labels = images.to(device), labels.to(device)
            outputs = model(images)
            dice_score += dice_coeff(outputs, labels)
    
    return dice_score / len(dataloader)

# --------------------------
# 可视化工具
# --------------------------
def visualize_sample(model, dataset, device, n_samples=3):
    model.eval()
    indices = np.random.choice(len(dataset), n_samples)
    
    plt.figure(figsize=(15, 5*n_samples))
    for i, idx in enumerate(indices):
        image, label = dataset[idx]
        with torch.no_grad():
            pred = model(image.unsqueeze(0).to(device)).cpu().squeeze()
        
        plt.subplot(n_samples, 3, i*3+1)
        plt.imshow(image.permute(1,2,0).numpy()[..., ::-1])  # RGB→BGR for matplotlib
        plt.title('Input')
        
        plt.subplot(n_samples, 3, i*3+2)
        plt.imshow(label.squeeze(), cmap='gray')
        plt.title('GT')
        
        plt.subplot(n_samples, 3, i*3+3)
        plt.imshow(pred > 0.5, cmap='gray')
        plt.title('Prediction')
    
    plt.tight_layout()
    plt.show()

# --------------------------
# 数据集创建函数（新增）
# --------------------------
def create_datasets():
    """创建训练集和验证集"""
    all_image_paths = [os.path.join(config.image_dir, f) for f in sorted(os.listdir(config.image_dir))]
    all_label_paths = [os.path.join(config.label_dir, f) for f in sorted(os.listdir(config.label_dir))]
    
    # 划分训练集和验证集（80%训练，20%验证）
    train_img, val_img, train_lbl, val_lbl = train_test_split(
        all_image_paths, all_label_paths, 
        test_size=0.2, 
        random_state=42  # 固定随机种子保证可复现性
    )
    
    train_set = MedicalDataset(train_img, train_lbl, train_transform)
    val_set = MedicalDataset(val_img, val_lbl, val_transform)
    
    return train_set, val_set

def test_model():
    # 测试可视化
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = EnhancedUNet().to(device)
    model.load_state_dict(torch.load(config.save_path))
    
    # 使用create_datasets获取验证集
    _, val_set = create_datasets()
    visualize_sample(model, val_set, device)
    


if __name__ == '__main__':
    # 训练模型
    # train_model()
    
    # 测试模型
    test_model()
    
    
