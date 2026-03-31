from modelUnet import ImprovedUNet


def predict_image(model: ImprovedUNet, processed_img: dict) -> dict:
    result = model.predict(processed_img)
    result['status'] = 'success'
    return result
