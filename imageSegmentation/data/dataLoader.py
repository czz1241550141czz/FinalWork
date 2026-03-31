from pathlib import Path
from typing import Iterable

VALID_EXTENSIONS = {'.svs', '.tif', '.tiff', '.png', '.jpg', '.jpeg'}


def validate_format(file_path: str | Path) -> bool:
    path = Path(file_path)
    return path.suffix.lower() in VALID_EXTENSIONS


class PathologyDataLoader:
    def __init__(self, base_storage_dir: str | Path = './data'):
        self.base_dir = Path(base_storage_dir)
        self.image_dir = self.base_dir / 'images'
        self.mask_dir = self.base_dir / 'masks'
        self.image_dir.mkdir(parents=True, exist_ok=True)
        self.mask_dir.mkdir(parents=True, exist_ok=True)

    def filter_valid_files(self, paths: Iterable[str | Path]) -> list[Path]:
        return [Path(path) for path in paths if validate_format(path)]
