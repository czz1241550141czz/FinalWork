from dataclasses import dataclass
from pathlib import Path


@dataclass
class ImprovedUNet:
    weights: str = 'best_v1.pth'

    def predict(self, processed_image: dict) -> dict:
        return {
            'mask_path': f"{processed_image['stem']}_mask.png",
            'overlay_path': f"{processed_image['stem']}_overlay.png",
            'weights_loaded': Path(self.weights).name,
            'normalized': processed_image.get('normalized', False),
        }
