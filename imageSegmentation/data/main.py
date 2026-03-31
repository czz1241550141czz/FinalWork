from pathlib import Path

from dataLoader import validate_format
from modelUnet import ImprovedUNet
from preprocessor import run_macenko
from trainer import predict_image


def health_check() -> dict:
    return {
        'status': 'ok',
        'pipeline': ['validate_format', 'run_macenko', 'ImprovedUNet', 'predict_image'],
    }


def process_new_biopsy(file_path: str | Path) -> dict:
    path = Path(file_path)
    if not validate_format(path):
        raise ValueError(f'Unsupported file format: {path.suffix}')

    processed_img = run_macenko(path)
    model = ImprovedUNet(weights='best_v1.pth')
    result = predict_image(model, processed_img)

    return {
        'input': str(path),
        'processed': processed_img,
        'result': result,
    }


if __name__ == '__main__':
    print(health_check())
