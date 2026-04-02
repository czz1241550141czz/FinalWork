import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image, ImageEnhance
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import InterpolationMode
from torchvision.transforms import functional as TF


BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = BASE_DIR.parent.parent
DEFAULT_DATASET_DIR = WORKSPACE_DIR / "data"
DEFAULT_IMAGE_DIR = DEFAULT_DATASET_DIR / "image"
DEFAULT_LABEL_DIR = DEFAULT_DATASET_DIR / "label"
DEFAULT_MODEL_DIR = BASE_DIR / "data" / "models"
DEFAULT_CONFIG_PATH = BASE_DIR / "data" / "system_config.json"
DEFAULT_MODEL_META_PATH = BASE_DIR / "data" / "model_meta.json"
DEFAULT_SUMMARY_PATH = DEFAULT_MODEL_DIR / "training_summary.json"


def seed_everything(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class DoubleConv(nn.Module):
    def __init__(self, in_channels: int, out_channels: int) -> None:
        super().__init__()
        self.double_conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 3, padding=1),
            nn.InstanceNorm2d(out_channels),
            nn.LeakyReLU(0.01, inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1),
            nn.InstanceNorm2d(out_channels),
            nn.LeakyReLU(0.01, inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.double_conv(x)


class EnhancedUNet(nn.Module):
    def __init__(self, in_channels: int = 3) -> None:
        super().__init__()
        self.enc1 = DoubleConv(in_channels, 32)
        self.enc2 = DoubleConv(32, 64)
        self.enc3 = DoubleConv(64, 128)
        self.enc4 = DoubleConv(128, 256)
        self.pool = nn.MaxPool2d(2)

        self.up3 = nn.ConvTranspose2d(256, 128, 2, 2)
        self.dec3 = DoubleConv(256, 128)
        self.up2 = nn.ConvTranspose2d(128, 64, 2, 2)
        self.dec2 = DoubleConv(128, 64)
        self.up1 = nn.ConvTranspose2d(64, 32, 2, 2)
        self.dec1 = DoubleConv(64, 32)
        self.out_conv = nn.Conv2d(32, 1, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool(e1))
        e3 = self.enc3(self.pool(e2))
        e4 = self.enc4(self.pool(e3))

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


class DiceBCELoss(nn.Module):
    def __init__(self, smooth: float = 1.0) -> None:
        super().__init__()
        self.smooth = smooth

    def forward(self, y_pred: torch.Tensor, y_true: torch.Tensor) -> torch.Tensor:
        bce = F.binary_cross_entropy(y_pred, y_true)
        y_pred = y_pred.reshape(-1)
        y_true = y_true.reshape(-1)
        intersection = (y_pred * y_true).sum()
        dice = 1 - (2.0 * intersection + self.smooth) / (y_pred.sum() + y_true.sum() + self.smooth)
        return bce + dice


def dice_coeff(y_pred: torch.Tensor, y_true: torch.Tensor, smooth: float = 1.0) -> torch.Tensor:
    y_pred = (y_pred > 0.5).float()
    y_true = (y_true > 0.5).float()
    intersection = (y_pred * y_true).sum(dim=(1, 2, 3))
    union = y_pred.sum(dim=(1, 2, 3)) + y_true.sum(dim=(1, 2, 3))
    return ((2.0 * intersection + smooth) / (union + smooth)).mean()


class MedicalDataset(Dataset):
    def __init__(
        self,
        image_paths: list[Path],
        label_paths: list[Path],
        image_size: int,
        augment: bool = False,
    ) -> None:
        self.image_paths = image_paths
        self.label_paths = label_paths
        self.image_size = image_size
        self.augment = augment

    def __len__(self) -> int:
        return len(self.image_paths)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        image = Image.open(self.image_paths[idx]).convert("RGB")
        mask = torch.load(self.label_paths[idx], map_location="cpu").float()

        image = TF.resize(image, [self.image_size, self.image_size], interpolation=InterpolationMode.BILINEAR)
        mask = TF.resize(
            mask.unsqueeze(0),
            [self.image_size, self.image_size],
            interpolation=InterpolationMode.NEAREST,
        ).squeeze(0)

        if self.augment:
            if random.random() < 0.5:
                image = TF.hflip(image)
                mask = TF.hflip(mask.unsqueeze(0)).squeeze(0)
            if random.random() < 0.5:
                image = TF.vflip(image)
                mask = TF.vflip(mask.unsqueeze(0)).squeeze(0)
            if random.random() < 0.3:
                image = ImageEnhance.Brightness(image).enhance(random.uniform(0.9, 1.1))
            if random.random() < 0.3:
                image = ImageEnhance.Contrast(image).enhance(random.uniform(0.9, 1.1))

        image_tensor = TF.to_tensor(image)
        image_tensor = TF.normalize(image_tensor, mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        mask_tensor = (mask > 0.5).float().unsqueeze(0)
        return image_tensor, mask_tensor


@dataclass
class TrainConfig:
    image_dir: Path
    label_dir: Path
    output_path: Path
    summary_path: Path
    config_path: Path
    model_meta_path: Path
    batch_size: int = 8
    epochs: int = 10
    learning_rate: float = 1e-4
    image_size: int = 256
    val_ratio: float = 0.2
    seed: int = 42
    num_workers: int = 0
    use_gpu: bool = False
    activate_in_backend: bool = True


def discover_pairs(image_dir: Path, label_dir: Path) -> tuple[list[Path], list[Path]]:
    image_paths = sorted([p for p in image_dir.iterdir() if p.is_file()])
    label_paths = sorted([p for p in label_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pt"])

    if not image_paths:
        raise FileNotFoundError(f"No training images found in {image_dir}")
    if not label_paths:
        raise FileNotFoundError(f"No training labels found in {label_dir}")
    if len(image_paths) != len(label_paths):
        raise ValueError(f"Image/label count mismatch: {len(image_paths)} images vs {len(label_paths)} labels")

    return image_paths, label_paths


def split_pairs(
    image_paths: list[Path],
    label_paths: list[Path],
    val_ratio: float,
    seed: int,
) -> tuple[list[Path], list[Path], list[Path], list[Path]]:
    indices = list(range(len(image_paths)))
    rng = random.Random(seed)
    rng.shuffle(indices)

    val_count = max(1, int(len(indices) * val_ratio))
    if len(indices) - val_count < 1:
        val_count = max(0, len(indices) - 1)

    val_indices = set(indices[:val_count])
    train_images = [image_paths[i] for i in indices if i not in val_indices]
    train_labels = [label_paths[i] for i in indices if i not in val_indices]
    val_images = [image_paths[i] for i in indices if i in val_indices]
    val_labels = [label_paths[i] for i in indices if i in val_indices]

    if not train_images or not val_images:
        raise ValueError("Dataset split failed. Need at least 1 training and 1 validation sample.")

    return train_images, val_images, train_labels, val_labels


def evaluate(model: nn.Module, dataloader: DataLoader, device: torch.device, criterion: nn.Module) -> tuple[float, float]:
    model.eval()
    total_loss = 0.0
    total_dice = 0.0

    with torch.no_grad():
        for images, masks in dataloader:
            images = images.to(device)
            masks = masks.to(device)
            outputs = model(images)
            loss = criterion(outputs, masks)
            total_loss += float(loss.item())
            total_dice += float(dice_coeff(outputs, masks).item())

    batches = max(1, len(dataloader))
    return total_loss / batches, total_dice / batches


def update_backend_config(weights_path: Path, config_path: Path, model_meta_path: Path) -> None:
    config: dict[str, Any] = {}
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding="utf-8"))

    config["defaultModelPath"] = str(weights_path.resolve())
    config["unetWeightsPath"] = str(weights_path.resolve())
    config["segmentationBackend"] = "unet"
    config.setdefault("gpuEnabled", False)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    meta = {"activeModel": weights_path.name}
    if model_meta_path.exists():
        current = json.loads(model_meta_path.read_text(encoding="utf-8"))
        current["activeModel"] = weights_path.name
        meta = current
    model_meta_path.parent.mkdir(parents=True, exist_ok=True)
    model_meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def train_model(config: TrainConfig) -> dict[str, Any]:
    seed_everything(config.seed)
    config.output_path.parent.mkdir(parents=True, exist_ok=True)
    config.summary_path.parent.mkdir(parents=True, exist_ok=True)

    image_paths, label_paths = discover_pairs(config.image_dir, config.label_dir)
    train_images, val_images, train_labels, val_labels = split_pairs(
        image_paths=image_paths,
        label_paths=label_paths,
        val_ratio=config.val_ratio,
        seed=config.seed,
    )

    train_set = MedicalDataset(train_images, train_labels, image_size=config.image_size, augment=True)
    val_set = MedicalDataset(val_images, val_labels, image_size=config.image_size, augment=False)

    train_loader = DataLoader(
        train_set,
        batch_size=config.batch_size,
        shuffle=True,
        num_workers=config.num_workers,
        pin_memory=config.use_gpu and torch.cuda.is_available(),
    )
    val_loader = DataLoader(
        val_set,
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=config.num_workers,
        pin_memory=config.use_gpu and torch.cuda.is_available(),
    )

    device = torch.device("cuda" if config.use_gpu and torch.cuda.is_available() else "cpu")
    model = EnhancedUNet().to(device)
    criterion = DiceBCELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="min", patience=2, factor=0.5)
    amp_enabled = device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=amp_enabled)

    best_val_dice = 0.0
    best_epoch = 0
    history: list[dict[str, float | int]] = []

    for epoch in range(1, config.epochs + 1):
        model.train()
        running_loss = 0.0
        running_dice = 0.0

        for images, masks in train_loader:
            images = images.to(device)
            masks = masks.to(device)

            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast(device_type=device.type, enabled=amp_enabled):
                outputs = model(images)
                loss = criterion(outputs, masks)

            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()

            running_loss += float(loss.item())
            running_dice += float(dice_coeff(outputs.detach(), masks).item())

        train_batches = max(1, len(train_loader))
        train_loss = running_loss / train_batches
        train_dice = running_dice / train_batches
        val_loss, val_dice = evaluate(model, val_loader, device, criterion)
        scheduler.step(val_loss)

        history.append(
            {
                "epoch": epoch,
                "trainLoss": round(train_loss, 6),
                "trainDice": round(train_dice, 6),
                "valLoss": round(val_loss, 6),
                "valDice": round(val_dice, 6),
            }
        )
        print(
            f"Epoch {epoch}/{config.epochs} "
            f"- train_loss={train_loss:.4f} train_dice={train_dice:.4f} "
            f"- val_loss={val_loss:.4f} val_dice={val_dice:.4f}"
        )

        if val_dice >= best_val_dice:
            best_val_dice = val_dice
            best_epoch = epoch
            torch.save(model.state_dict(), config.output_path)
            print(f"Saved best model to {config.output_path}")

    summary = {
        "dataset": {
            "imageDir": str(config.image_dir.resolve()),
            "labelDir": str(config.label_dir.resolve()),
            "totalSamples": len(image_paths),
            "trainSamples": len(train_images),
            "valSamples": len(val_images),
        },
        "training": {
            "epochs": config.epochs,
            "batchSize": config.batch_size,
            "learningRate": config.learning_rate,
            "imageSize": config.image_size,
            "device": device.type,
            "bestEpoch": best_epoch,
            "bestValDice": round(best_val_dice, 6),
            "weightsPath": str(config.output_path.resolve()),
        },
        "history": history,
    }
    config.summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    if config.activate_in_backend:
        update_backend_config(config.output_path, config.config_path, config.model_meta_path)

    return summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train UNet weights and activate them in the backend.")
    parser.add_argument("--image-dir", type=Path, default=DEFAULT_IMAGE_DIR)
    parser.add_argument("--label-dir", type=Path, default=DEFAULT_LABEL_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_MODEL_DIR / "best_model_vahadane.pth")
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY_PATH)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--image-size", type=int, default=256)
    parser.add_argument("--val-ratio", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--use-gpu", action="store_true")
    parser.add_argument("--skip-activate", action="store_true")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    summary = train_model(
        TrainConfig(
            image_dir=args.image_dir,
            label_dir=args.label_dir,
            output_path=args.output,
            summary_path=args.summary,
            config_path=DEFAULT_CONFIG_PATH,
            model_meta_path=DEFAULT_MODEL_META_PATH,
            batch_size=args.batch_size,
            epochs=args.epochs,
            learning_rate=args.lr,
            image_size=args.image_size,
            val_ratio=args.val_ratio,
            seed=args.seed,
            num_workers=args.num_workers,
            use_gpu=args.use_gpu,
            activate_in_backend=not args.skip_activate,
        )
    )
    print(json.dumps(summary["training"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
