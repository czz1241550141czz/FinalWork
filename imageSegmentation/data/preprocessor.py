from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance, ImageOps


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def run_white_balance(src_path: str | Path, dst_path: str | Path) -> Path:
    src = Path(src_path)
    dst = Path(dst_path)
    _ensure_parent(dst)

    with Image.open(src).convert("RGB") as img:
        balanced = ImageOps.autocontrast(img)
        balanced.save(dst)
    return dst


def run_macenko_like_normalization(src_path: str | Path, dst_path: str | Path) -> Path:
    src = Path(src_path)
    dst = Path(dst_path)
    _ensure_parent(dst)

    with Image.open(src).convert("RGB") as img:
        # Practical substitute of stain normalization in pure-Pillow pipeline.
        color = ImageEnhance.Color(img).enhance(1.1)
        contrast = ImageEnhance.Contrast(color).enhance(1.12)
        normalized = ImageEnhance.Brightness(contrast).enhance(1.02)
        normalized.save(dst)
    return dst


def create_augmentations(src_path: str | Path, output_dir: str | Path) -> list[Path]:
    src = Path(src_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    variants: list[Path] = []
    with Image.open(src).convert("RGB") as img:
        ops = [
            ("rot90", img.rotate(90, expand=True)),
            ("flip_h", ImageOps.mirror(img)),
            ("flip_v", ImageOps.flip(img)),
            ("bright_up", ImageEnhance.Brightness(img).enhance(1.18)),
            ("bright_down", ImageEnhance.Brightness(img).enhance(0.84)),
        ]
        for suffix, variant in ops:
            dst = out / f"{src.stem}_{suffix}.png"
            variant.save(dst)
            variants.append(dst)
    return variants


def slice_to_patches(src_path: str | Path, output_dir: str | Path, patch_size: tuple[int, int] = (512, 512)) -> list[Path]:
    src = Path(src_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    patches: list[Path] = []
    with Image.open(src).convert("RGB") as img:
        w, h = img.size
        pw, ph = patch_size
        idx = 0
        for top in range(0, h, ph):
            for left in range(0, w, pw):
                right = min(left + pw, w)
                bottom = min(top + ph, h)
                crop = img.crop((left, top, right, bottom))
                if crop.size != patch_size:
                    padded = Image.new("RGB", patch_size, (255, 255, 255))
                    padded.paste(crop, (0, 0))
                    crop = padded
                dst = out / f"{src.stem}_patch_{idx:04d}.png"
                crop.save(dst)
                patches.append(dst)
                idx += 1
    return patches


def run_preprocessing_pipeline(
    image_path: str | Path,
    processed_dir: str | Path,
    patch_dir: str | Path,
    options: dict[str, Any],
) -> dict[str, Any]:
    src = Path(image_path)
    p_dir = Path(processed_dir)
    patch_output = Path(patch_dir) / src.stem

    current_path = src
    outputs: dict[str, Any] = {
        "white_balance": None,
        "normalized": None,
        "augmentations": [],
        "patches": [],
    }

    if options.get("whiteBalance", True):
        wb_path = p_dir / f"{src.stem}_wb.png"
        run_white_balance(current_path, wb_path)
        outputs["white_balance"] = wb_path
        current_path = wb_path

    if options.get("colorNormalization", True):
        norm_path = p_dir / f"{src.stem}_norm.png"
        run_macenko_like_normalization(current_path, norm_path)
        outputs["normalized"] = norm_path
        current_path = norm_path

    if options.get("augmentation", False):
        outputs["augmentations"] = create_augmentations(current_path, p_dir / f"{src.stem}_aug")

    if options.get("sliceWSI", True):
        outputs["patches"] = slice_to_patches(current_path, patch_output)

    return {
        "source": str(src),
        "processed_base": str(current_path),
        "white_balance": str(outputs["white_balance"]) if outputs["white_balance"] else None,
        "normalized": str(outputs["normalized"]) if outputs["normalized"] else None,
        "augmentations": [str(x) for x in outputs["augmentations"]],
        "patches": [str(x) for x in outputs["patches"]],
    }
