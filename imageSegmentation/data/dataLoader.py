import hashlib
import os
import random
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

VALID_EXTENSIONS = {".svs", ".tif", ".tiff", ".png", ".jpg", ".jpeg"}
WSI_EXTENSIONS = {".svs", ".tif", ".tiff"}
PATCH_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}
PATCH_TARGET_SIZE = (512, 512)

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC_PREFIX = b"\xff\xd8"
TIFF_MAGIC_HEADERS = {b"II*\x00", b"MM\x00*"}


def validate_format(file_path: str | Path) -> bool:
    return Path(file_path).suffix.lower() in VALID_EXTENSIONS


def _read_header(path: Path, size: int = 16) -> bytes:
    with path.open("rb") as f:
        return f.read(size)


def validate_content(file_path: str | Path) -> tuple[bool, str]:
    path = Path(file_path)
    ext = path.suffix.lower()
    if not path.exists() or not path.is_file():
        return False, "File does not exist."
    if ext not in VALID_EXTENSIONS:
        return False, f"Unsupported extension: {ext}"

    header = _read_header(path)
    if ext == ".png":
        valid = header.startswith(PNG_MAGIC)
        return (valid, "ok" if valid else "Invalid PNG signature.")
    if ext in {".jpg", ".jpeg"}:
        valid = header.startswith(JPEG_MAGIC_PREFIX)
        return (valid, "ok" if valid else "Invalid JPEG signature.")
    if ext in {".svs", ".tif", ".tiff"}:
        valid = header[:4] in TIFF_MAGIC_HEADERS
        return (valid, "ok" if valid else "Invalid TIFF/SVS signature.")

    return False, "Unsupported format."


def classify_image_type(file_path: str | Path) -> str:
    ext = Path(file_path).suffix.lower()
    if ext in WSI_EXTENSIONS:
        return "wsi"
    if ext in PATCH_EXTENSIONS:
        return "patch"
    return "unknown"


def get_patch_size(file_path: str | Path) -> tuple[int, int] | None:
    try:
        from PIL import Image
    except Exception:
        return None

    path = Path(file_path)
    if path.suffix.lower() not in PATCH_EXTENSIONS:
        return None
    with Image.open(path) as img:
        return img.size


def calc_sha256(file_path: str | Path) -> str:
    hash_obj = hashlib.sha256()
    with Path(file_path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hash_obj.update(chunk)
    return hash_obj.hexdigest()


def safe_name(file_name: str) -> str:
    return os.path.basename(file_name).replace("\\", "_").replace("/", "_")


def split_dataset_ids(ids: list[str], seed: int = 42) -> dict[str, list[str]]:
    copied = ids[:]
    random.Random(seed).shuffle(copied)
    total = len(copied)
    train_end = int(total * 0.8)
    val_end = train_end + int(total * 0.1)

    train_ids = copied[:train_end]
    val_ids = copied[train_end:val_end]
    test_ids = copied[val_end:]

    # keep at least 1 sample in val/test when possible
    if total >= 3 and len(val_ids) == 0:
        val_ids = [train_ids.pop()]
    if total >= 3 and len(test_ids) == 0:
        test_ids = [train_ids.pop()]

    return {"train": train_ids, "val": val_ids, "test": test_ids}


@dataclass
class StoredImage:
    id: str
    name: str
    path: Path
    relative_url: str
    size: int
    suffix: str
    image_type: str
    patch_size: tuple[int, int] | None


class PathologyDataLoader:
    def __init__(self, base_storage_dir: str | Path):
        self.base_dir = Path(base_storage_dir)
        self.image_dir = self.base_dir / "images"
        self.mask_dir = self.base_dir / "masks"
        self.processed_dir = self.base_dir / "processed"
        self.patch_dir = self.base_dir / "patches"
        self.dataset_cache_dir = self.base_dir / "dataset_cache"
        self.export_dir = self.base_dir / "exports"
        self.index_dir = self.base_dir / "indexes"
        self.model_dir = self.base_dir / "models"

        for p in [
            self.image_dir,
            self.mask_dir,
            self.processed_dir,
            self.patch_dir,
            self.dataset_cache_dir,
            self.export_dir,
            self.index_dir,
            self.model_dir,
        ]:
            p.mkdir(parents=True, exist_ok=True)

        self.dataset_presets = {
            "Camelyon16": Path(
                os.getenv(
                    "CAMELYON16_TRAIN_PATH",
                    str((self.base_dir / "datasets" / "camelyon16" / "training").resolve()),
                )
            ),
            "UNetLocal": Path(
                os.getenv(
                    "UNET_LOCAL_IMAGE_PATH",
                    str((self.base_dir / "datasets" / "unet" / "image").resolve()),
                )
            ),
        }

    def filter_valid_files(self, paths: Iterable[str | Path]) -> list[Path]:
        return [Path(path) for path in paths if validate_format(path)]

    def scan_folder(self, folder_path: str | Path, recursive: bool = True) -> list[Path]:
        folder = Path(folder_path)
        if not folder.exists() or not folder.is_dir():
            return []
        iterator = folder.rglob("*") if recursive else folder.glob("*")
        files = [p for p in iterator if p.is_file()]
        return self.filter_valid_files(files)

    def store_image_file(self, src_path: str | Path, original_name: str | None = None) -> StoredImage:
        src = Path(src_path)
        image_id = uuid.uuid4().hex
        display_name = safe_name(original_name or src.name)
        dst_name = f"{image_id}_{display_name}"
        dst = self.image_dir / dst_name
        dst.write_bytes(src.read_bytes())

        patch_size = get_patch_size(dst)
        return StoredImage(
            id=image_id,
            name=display_name,
            path=dst,
            relative_url=f"/files/images/{dst.name}",
            size=dst.stat().st_size,
            suffix=dst.suffix.lower(),
            image_type=classify_image_type(dst),
            patch_size=patch_size,
        )

    def store_mask_file(self, src_path: str | Path, image_id: str, original_name: str | None = None) -> Path:
        src = Path(src_path)
        display_name = safe_name(original_name or src.name)
        dst = self.mask_dir / f"{image_id}_{display_name}"
        dst.write_bytes(src.read_bytes())
        return dst

    def dataset_path(self, dataset_name: str) -> Path | None:
        return self.dataset_presets.get(dataset_name)
