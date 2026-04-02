from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def _load_torch() -> tuple[Any, Any]:
    try:
        import torch
        import torch.nn as nn
    except Exception as exc:
        raise RuntimeError("PyTorch is required for UNet runtime.") from exc
    return torch, nn


def _build_unet(torch: Any, nn: Any):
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

        def forward(self, x):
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

        def forward(self, x):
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

    return EnhancedUNet


def _to_input_tensor(image: Image.Image, torch: Any):
    arr = np.asarray(image).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    arr = (arr - mean) / std
    arr = np.transpose(arr, (2, 0, 1))
    return torch.from_numpy(arr).unsqueeze(0)


def run_unet_inference(
    image_path: Path,
    out_mask_path: Path,
    out_overlay_path: Path,
    weights_path: Path,
    use_gpu: bool = False,
    image_size: int = 256,
) -> None:
    if not weights_path.exists():
        raise FileNotFoundError(f"UNet weights not found: {weights_path}")

    torch, nn = _load_torch()
    EnhancedUNet = _build_unet(torch, nn)

    device = torch.device("cuda" if use_gpu and torch.cuda.is_available() else "cpu")
    model = EnhancedUNet().to(device)
    state = torch.load(weights_path, map_location=device)
    model.load_state_dict(state, strict=False)
    model.eval()

    with Image.open(image_path).convert("RGB") as raw:
        orig_size = raw.size
        resized = raw.resize((image_size, image_size), Image.BILINEAR)
        x = _to_input_tensor(resized, torch).to(device)

        with torch.no_grad():
            pred = model(x).detach().cpu().squeeze().numpy()

        binary = (pred > 0.5).astype(np.uint8) * 255
        mask = Image.fromarray(binary, mode="L").resize(orig_size, Image.NEAREST)

        out_mask_path.parent.mkdir(parents=True, exist_ok=True)
        mask.save(out_mask_path)

        base = raw.convert("RGBA")
        alpha = mask.point(lambda p: 140 if p > 127 else 0)
        red_layer = Image.new("RGBA", base.size, (255, 0, 0, 0))
        red_layer.putalpha(alpha)
        overlay = Image.alpha_composite(base, red_layer)

        out_overlay_path.parent.mkdir(parents=True, exist_ok=True)
        overlay.save(out_overlay_path)
