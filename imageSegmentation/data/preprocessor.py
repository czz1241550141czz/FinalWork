from pathlib import Path


def run_macenko(file_path: str | Path) -> dict:
    path = Path(file_path)
    return {
        'source_path': str(path),
        'normalized': True,
        'file_name': path.name,
        'stem': path.stem,
    }
