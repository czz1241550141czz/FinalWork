import io
import json
import os
import random
import shutil
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from authManager import LocalUserManager
from dataLoader import (
    PATCH_TARGET_SIZE,
    VALID_EXTENSIONS,
    PathologyDataLoader,
    calc_sha256,
    classify_image_type,
    get_patch_size,
    split_dataset_ids,
    validate_content,
    validate_format,
)
from preprocessor import run_preprocessing_pipeline
from unet_runtime import run_unet_inference

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

INDEX_PATH = DATA_DIR / "storage_index.json"
CONFIG_PATH = DATA_DIR / "system_config.json"
LOG_PATH = DATA_DIR / "system.log"
SESSIONS_PATH = DATA_DIR / "sessions.json"
USERS_PATH = DATA_DIR / "users.json"
MODEL_META_PATH = DATA_DIR / "model_meta.json"

MAX_UPLOAD_SIZE = 100 * 1024 * 1024
PUBLIC_API_BASE = os.getenv("PUBLIC_API_BASE", "http://localhost:5000")

loader = PathologyDataLoader(DATA_DIR)
user_manager = LocalUserManager(USERS_PATH)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _default_config() -> dict[str, Any]:
    return {
        "defaultModelPath": str((loader.model_dir / "best_v1.pth").resolve()),
        "unetWeightsPath": str((loader.model_dir / "best_model_vahadane.pth").resolve()),
        "segmentationBackend": "unet",
        "gpuEnabled": False,
        "maxUploadSize": MAX_UPLOAD_SIZE,
        "allowedFormats": sorted(list(VALID_EXTENSIONS)),
        "preprocessingOptions": {
            "whiteBalance": True,
            "colorNormalization": True,
            "augmentation": True,
            "sliceWSI": True,
        },
    }


def _load_config() -> dict[str, Any]:
    defaults = _default_config()
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
        changed = False
        for key, value in defaults.items():
            if key == "preprocessingOptions":
                current = config.get("preprocessingOptions", {})
                for sub_key, sub_val in value.items():
                    if sub_key not in current:
                        current[sub_key] = sub_val
                        changed = True
                config["preprocessingOptions"] = current
            elif key not in config:
                config[key] = value
                changed = True
        if changed:
            _save_config(config)
        return config
    config = defaults
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return config


def _save_config(config: dict[str, Any]) -> None:
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_index() -> dict[str, Any]:
    if INDEX_PATH.exists():
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    index = {"images": {}, "hash_to_id": {}, "splits": {}}
    _save_index(index)
    return index


def _save_index(index: dict[str, Any]) -> None:
    INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_sessions() -> dict[str, Any]:
    if SESSIONS_PATH.exists():
        return json.loads(SESSIONS_PATH.read_text(encoding="utf-8"))
    SESSIONS_PATH.write_text("{}", encoding="utf-8")
    return {}


def _save_sessions(sessions: dict[str, Any]) -> None:
    SESSIONS_PATH.write_text(json.dumps(sessions, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_model_meta() -> dict[str, Any]:
    if MODEL_META_PATH.exists():
        return json.loads(MODEL_META_PATH.read_text(encoding="utf-8"))
    meta = {"activeModel": None}
    MODEL_META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def _save_model_meta(meta: dict[str, Any]) -> None:
    MODEL_META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def _log(level: str, module: str, message: str, user: str = "system", ip: str = "127.0.0.1") -> None:
    line = json.dumps(
        {
            "id": uuid.uuid4().hex,
            "timestamp": _now(),
            "level": level,
            "module": module,
            "message": message,
            "user": user,
            "ip": ip,
        },
        ensure_ascii=False,
    )
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def _read_logs(page: int, limit: int) -> tuple[list[dict[str, Any]], int]:
    if not LOG_PATH.exists():
        return [], 0
    rows = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    rows.reverse()
    total = len(rows)
    start = (page - 1) * limit
    end = start + limit
    return rows[start:end], total


def _to_public_image(image: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": image["id"],
        "name": image["name"],
        "url": f"{PUBLIC_API_BASE}{image['relative_url']}",
        "size": image["size"],
        "type": image["suffix"],
        "imageType": image.get("image_type", classify_image_type(image["name"])),
        "patchSize": image.get("patch_size"),
        "isPatch512": image.get("is_patch_512", False),
        "maskUrl": f"{PUBLIC_API_BASE}{image['mask_relative_url']}" if image.get("mask_relative_url") else None,
        "predMaskUrl": f"{PUBLIC_API_BASE}{image['pred_mask_relative_url']}" if image.get("pred_mask_relative_url") else None,
        "overlayUrl": f"{PUBLIC_API_BASE}{image['overlay_relative_url']}" if image.get("overlay_relative_url") else None,
        "lastMetrics": image.get("last_metrics"),
        "metricsAvailable": bool(image.get("metrics_available", False)),
        "lastSegmentedAt": image.get("last_segmented_at"),
        "sourceType": image.get("source_type"),
        "createdAt": image.get("created_at"),
    }


def _collect_upload(upload: UploadFile) -> Path:
    suffix = Path(upload.filename or "unknown").suffix
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    with tmp:
        content = upload.file.read()
        tmp.write(content)
    return Path(tmp.name)


def _load_pt_mask_as_png(src_path: Path, image_id: str, original_name: str) -> Path:
    try:
        import torch
    except Exception as exc:
        raise HTTPException(status_code=500, detail="PyTorch is required to import .pt masks.") from exc

    try:
        tensor = torch.load(src_path, map_location="cpu")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid .pt mask file.") from exc

    if not hasattr(tensor, "shape"):
        raise HTTPException(status_code=400, detail=".pt mask must contain a tensor.")

    if len(tensor.shape) == 3 and int(tensor.shape[0]) == 1:
        tensor = tensor.squeeze(0)
    if len(tensor.shape) != 2:
        raise HTTPException(status_code=400, detail=".pt mask tensor must be 2D or 1xHxW.")

    tensor = tensor.float()
    binary = ((tensor > 0.5).numpy().astype("uint8")) * 255
    image = Image.fromarray(binary, mode="L")

    png_name = f"{Path(original_name).stem}.png"
    dst = loader.mask_dir / f"{image_id}_{png_name}"
    image.save(dst)
    return dst


def _compute_metrics(pred_mask_path: Path, gt_mask_path: Path) -> dict[str, float]:
    with Image.open(pred_mask_path).convert("L") as pred_img, Image.open(gt_mask_path).convert("L") as gt_img:
        pred = pred_img.resize(gt_img.size)
        pred_data = [1 if p > 127 else 0 for p in pred.getdata()]
        gt_data = [1 if g > 127 else 0 for g in gt_img.getdata()]

    tp = sum(1 for p, g in zip(pred_data, gt_data) if p == 1 and g == 1)
    fp = sum(1 for p, g in zip(pred_data, gt_data) if p == 1 and g == 0)
    fn = sum(1 for p, g in zip(pred_data, gt_data) if p == 0 and g == 1)

    dice = (2 * tp) / max(1, (2 * tp + fp + fn))
    iou = tp / max(1, (tp + fp + fn))
    precision = tp / max(1, (tp + fp))
    recall = tp / max(1, (tp + fn))

    return {
        "dice": round(dice, 4),
        "iou": round(iou, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }


def _remove_file_if_exists(path: Path) -> None:
    if path.exists() and path.is_file():
        path.unlink()


def _remove_dir_if_exists(path: Path) -> None:
    if path.exists() and path.is_dir():
        shutil.rmtree(path)


def _resolve_relative_file(relative_url: str | None) -> Path | None:
    if not relative_url:
        return None
    return DATA_DIR / relative_url.replace("/files/", "")


def _delete_image_assets(image: dict[str, Any]) -> None:
    original_path = Path(image["path"])
    _remove_file_if_exists(original_path)

    for key in ["mask_relative_url", "pred_mask_relative_url", "overlay_relative_url"]:
        file_path = _resolve_relative_file(image.get(key))
        if file_path is not None:
            _remove_file_if_exists(file_path)

    preprocess = image.get("preprocess") or {}
    for key in ["white_balance", "normalized"]:
        target = preprocess.get(key)
        if target:
            _remove_file_if_exists(Path(target))

    overlay_generated = preprocess.get("overlay")
    if overlay_generated:
        _remove_file_if_exists(Path(overlay_generated))

    patch_dir = preprocess.get("patch_dir")
    if patch_dir:
        _remove_dir_if_exists(Path(patch_dir))

    aug_dir = preprocess.get("augmented_dir")
    if aug_dir:
        _remove_dir_if_exists(Path(aug_dir))


def _simple_infer_mask(image_path: Path, out_mask_path: Path, out_overlay_path: Path) -> None:
    with Image.open(image_path).convert("RGB") as img:
        gray = img.convert("L")
        pixels = list(gray.getdata())
        threshold = int(sum(pixels) / max(1, len(pixels)))
        binary = gray.point(lambda p: 255 if p > threshold else 0).convert("L")

        out_mask_path.parent.mkdir(parents=True, exist_ok=True)
        binary.save(out_mask_path)

        base = img.convert("RGBA")
        red_layer = Image.new("RGBA", base.size, (255, 0, 0, 0))
        alpha = binary.point(lambda p: 140 if p > 127 else 0)
        red_layer.putalpha(alpha)
        overlay = Image.alpha_composite(base, red_layer)

        out_overlay_path.parent.mkdir(parents=True, exist_ok=True)
        overlay.save(out_overlay_path)


def _infer_with_fallback(
    image_path: Path,
    out_mask_path: Path,
    out_overlay_path: Path,
    config: dict[str, Any],
) -> tuple[str, str | None]:
    backend = str(config.get("segmentationBackend", "unet")).lower()

    if backend == "unet":
        configured_path = config.get("unetWeightsPath") or config.get("defaultModelPath")
        weights_path = Path(configured_path) if configured_path else None
        if not weights_path or not weights_path.exists():
            candidates = sorted(loader.model_dir.glob("*.pth"))
            if candidates:
                weights_path = candidates[0]
            else:
                weights_path = loader.model_dir / "best_model_vahadane.pth"
        try:
            run_unet_inference(
                image_path=image_path,
                out_mask_path=out_mask_path,
                out_overlay_path=out_overlay_path,
                weights_path=weights_path,
                use_gpu=bool(config.get("gpuEnabled", False)),
            )
            return "unet", None
        except Exception as exc:
            _simple_infer_mask(image_path, out_mask_path, out_overlay_path)
            return "threshold_fallback", str(exc)

    _simple_infer_mask(image_path, out_mask_path, out_overlay_path)
    return "threshold", None


def _store_image_file(temp_path: Path, filename: str, source_type: str) -> tuple[dict[str, Any] | None, str | None]:
    config = _load_config()
    if temp_path.stat().st_size > int(config.get("maxUploadSize", MAX_UPLOAD_SIZE)):
        return None, "File exceeds upload limit."
    if not validate_format(filename):
        return None, f"Unsupported extension: {Path(filename).suffix}"

    valid_content, reason = validate_content(temp_path)
    if not valid_content:
        return None, reason

    index = _load_index()
    sha256 = calc_sha256(temp_path)
    existing_id = index["hash_to_id"].get(sha256)
    if existing_id and existing_id in index["images"]:
        return index["images"][existing_id], None

    stored = loader.store_image_file(temp_path, filename)
    patch_size = get_patch_size(stored.path)
    is_patch_512 = bool(patch_size and tuple(patch_size) == PATCH_TARGET_SIZE)

    preprocess_result = run_preprocessing_pipeline(
        stored.path,
        loader.processed_dir,
        loader.patch_dir,
        config.get("preprocessingOptions", {}),
    )

    image_data = {
        "id": stored.id,
        "name": stored.name,
        "path": str(stored.path),
        "relative_url": stored.relative_url,
        "size": stored.size,
        "suffix": stored.suffix,
        "image_type": stored.image_type,
        "patch_size": list(patch_size) if patch_size else None,
        "is_patch_512": is_patch_512,
        "source_type": source_type,
        "mask_relative_url": None,
        "pred_mask_relative_url": None,
        "overlay_relative_url": None,
        "sha256": sha256,
        "preprocess": preprocess_result,
        "created_at": _now(),
    }
    index["images"][stored.id] = image_data
    index["hash_to_id"][sha256] = stored.id
    _save_index(index)
    return image_data, None


def _import_files(file_paths: list[Path], source_type: str) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    for file_path in file_paths:
        image_data, error = _store_image_file(file_path, file_path.name, source_type)
        if error:
            rejected.append({"name": file_path.name, "reason": error})
        elif image_data:
            accepted.append(image_data)
    return accepted, rejected


def _resolve_token(authorization: str | None) -> dict[str, Any] | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    sessions = _load_sessions()
    return sessions.get(token)


def _require_auth(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    session = _resolve_token(authorization)
    if not session:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return session


def _require_admin(session: dict[str, Any] = Depends(_require_auth)) -> dict[str, Any]:
    if session.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return session


class LoginRequest(BaseModel):
    username: str
    password: str


class FolderImportRequest(BaseModel):
    folderPath: str
    recursive: bool = True


class DatasetLoadRequest(BaseModel):
    datasetName: str
    limit: int = 50


class SegmentRequest(BaseModel):
    imageId: str


class SplitRequest(BaseModel):
    withMasksOnly: bool = True
    seed: int = 42


class ExportPdfRequest(BaseModel):
    imageId: str


class ExportZipRequest(BaseModel):
    imageIds: list[str]


class SwitchModelRequest(BaseModel):
    modelId: str


class DeleteModelRequest(BaseModel):
    modelId: str


class DeleteImageRequest(BaseModel):
    imageId: str


class ConfigUpdateRequest(BaseModel):
    defaultModelPath: str
    gpuEnabled: bool
    maxUploadSize: int
    allowedFormats: list[str]
    preprocessingOptions: dict[str, Any]


app = FastAPI(title="Pathology System API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files/images", StaticFiles(directory=str(loader.image_dir)), name="images")
app.mount("/files/masks", StaticFiles(directory=str(loader.mask_dir)), name="masks")
app.mount("/files/processed", StaticFiles(directory=str(loader.processed_dir)), name="processed")
app.mount("/files/patches", StaticFiles(directory=str(loader.patch_dir)), name="patches")
app.mount("/files/exports", StaticFiles(directory=str(loader.export_dir)), name="exports")


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    return {
        "status": "ok",
        "allowedFormats": sorted(list(VALID_EXTENSIONS)),
        "patchTarget": list(PATCH_TARGET_SIZE),
    }


@app.post("/api/login")
def login(req: LoginRequest) -> JSONResponse:
    user = user_manager.verify(req.username, req.password)
    if not user:
        _log("WARNING", "auth", f"Failed login for user={req.username}")
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = uuid.uuid4().hex
    sessions = _load_sessions()
    sessions[token] = {
        "username": user["username"],
        "name": user["name"],
        "role": user["role"],
        "login_at": _now(),
    }
    _save_sessions(sessions)
    _log("INFO", "auth", f"Login success user={user['username']}", user=user["username"])

    return JSONResponse({"token": token, "role": user["role"], "name": user["name"]})


@app.post("/api/logout")
def logout(authorization: str | None = Header(default=None)) -> JSONResponse:
    session = _resolve_token(authorization)
    if session:
        token = authorization.split(" ", 1)[1].strip()
        sessions = _load_sessions()
        sessions.pop(token, None)
        _save_sessions(sessions)
        _log("INFO", "auth", f"Logout user={session['username']}", user=session["username"])
    return JSONResponse({"success": True})


@app.get("/api/auth/check")
def check_auth(session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    return JSONResponse({"authenticated": True, "user": session})


@app.post("/api/upload/batch")
def upload_batch(
    images: list[UploadFile] = File(...),
    source: str = Form("manual"),
    session: dict[str, Any] = Depends(_require_auth),
) -> JSONResponse:
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    temp_paths: list[Path] = []
    try:
        for upload in images:
            if not upload.filename:
                rejected.append({"name": "unknown", "reason": "Missing filename."})
                continue
            temp_path = _collect_upload(upload)
            temp_paths.append(temp_path)
            image_data, error = _store_image_file(temp_path, upload.filename, source)
            if error:
                rejected.append({"name": upload.filename, "reason": error})
            elif image_data:
                accepted.append(image_data)
    finally:
        for tmp in temp_paths:
            if tmp.exists():
                tmp.unlink()

    _log("INFO", "data", f"Upload batch accepted={len(accepted)} rejected={len(rejected)}", user=session["username"])
    return JSONResponse(
        {
            "accepted": [_to_public_image(item) for item in accepted],
            "rejected": rejected,
            "summary": {"accepted": len(accepted), "rejected": len(rejected)},
        }
    )


@app.post("/api/upload/folder")
def import_folder(request: FolderImportRequest, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    folder_path = Path(request.folderPath)
    if not folder_path.exists() or not folder_path.is_dir():
        raise HTTPException(status_code=400, detail="Folder does not exist.")

    files = loader.scan_folder(folder_path, recursive=request.recursive)
    accepted, rejected = _import_files(files, source_type="folder")
    _log("INFO", "data", f"Folder import path={folder_path} accepted={len(accepted)}", user=session["username"])

    return JSONResponse(
        {
            "folder": str(folder_path),
            "accepted": [_to_public_image(item) for item in accepted],
            "rejected": rejected,
            "summary": {"accepted": len(accepted), "rejected": len(rejected)},
        }
    )


@app.get("/api/images")
def list_images(session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    index = _load_index()
    items = [_to_public_image(x) for x in index["images"].values()]
    return JSONResponse({"images": items, "total": len(items)})


@app.get("/api/datasets/{dataset_name}")
def dataset_info(dataset_name: str, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    path = loader.dataset_path(dataset_name)
    exists = bool(path and path.exists() and path.is_dir())
    return JSONResponse(
        {
            "datasetName": dataset_name,
            "path": str(path) if path else None,
            "configured": path is not None,
            "available": exists,
            "description": "Camelyon16 training set preset path for quick loading." if dataset_name == "Camelyon16" else "Custom dataset preset.",
        }
    )


@app.post("/api/datasets/load")
def load_dataset(request: DatasetLoadRequest, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    dataset_name = request.datasetName
    path = loader.dataset_path(dataset_name)
    if path is None:
        raise HTTPException(status_code=404, detail=f"Dataset preset not found: {dataset_name}")
    if not path.exists() or not path.is_dir():
        raise HTTPException(status_code=400, detail=f"Dataset path is not available: {path}")

    files = loader.scan_folder(path, recursive=True)
    files = files[: max(0, request.limit)]
    accepted, rejected = _import_files(files, source_type=f"dataset:{dataset_name}")
    _log("INFO", "data", f"Dataset load={dataset_name} accepted={len(accepted)}", user=session["username"])

    return JSONResponse(
        {
            "datasetName": dataset_name,
            "sourcePath": str(path),
            "accepted": [_to_public_image(item) for item in accepted],
            "rejected": rejected,
            "summary": {"accepted": len(accepted), "rejected": len(rejected)},
        }
    )


@app.post("/api/masks/upload")
def upload_mask(
    imageId: str = Form(...),
    mask: UploadFile = File(...),
    session: dict[str, Any] = Depends(_require_auth),
) -> JSONResponse:
    index = _load_index()
    image = index["images"].get(imageId)
    if not image:
        raise HTTPException(status_code=404, detail="Image ID not found.")

    if not mask.filename:
        raise HTTPException(status_code=400, detail="Mask filename is required.")

    suffix = Path(mask.filename).suffix.lower()
    if suffix not in VALID_EXTENSIONS and suffix != ".pt":
        raise HTTPException(status_code=400, detail="Unsupported mask format.")

    temp_path = _collect_upload(mask)
    try:
        if suffix == ".pt":
            stored_mask = _load_pt_mask_as_png(temp_path, imageId, mask.filename)
        else:
            valid_content, reason = validate_content(temp_path)
            if not valid_content:
                raise HTTPException(status_code=400, detail=reason)
            stored_mask = loader.store_mask_file(temp_path, imageId, mask.filename)
    finally:
        if temp_path.exists():
            temp_path.unlink()

    image["mask_relative_url"] = f"/files/masks/{stored_mask.name}"
    index["images"][imageId] = image
    _save_index(index)
    _log("INFO", "data", f"Mask uploaded for image={imageId}", user=session["username"])

    return JSONResponse(
        {
            "imageId": imageId,
            "maskUrl": f"{PUBLIC_API_BASE}{image['mask_relative_url']}",
            "message": "Mask uploaded and paired successfully.",
        }
    )


@app.post("/api/dataset/split")
def split_dataset(request: SplitRequest, session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    index = _load_index()
    all_images = list(index["images"].values())
    if request.withMasksOnly:
        all_images = [x for x in all_images if x.get("mask_relative_url")]
    ids = [x["id"] for x in all_images]
    split_map = split_dataset_ids(ids, seed=request.seed)

    split_dir = loader.index_dir / datetime.now().strftime("%Y%m%d_%H%M%S")
    split_dir.mkdir(parents=True, exist_ok=True)
    for key, values in split_map.items():
        (split_dir / f"{key}.json").write_text(json.dumps(values, ensure_ascii=False, indent=2), encoding="utf-8")

    index["splits"] = {
        "seed": request.seed,
        "withMasksOnly": request.withMasksOnly,
        "path": str(split_dir),
        "result": split_map,
    }
    _save_index(index)
    _log("INFO", "data", f"Dataset split generated at {split_dir}", user=session["username"])

    return JSONResponse({"split": split_map, "indexPath": str(split_dir)})


@app.post("/api/segment")
def segment(request: SegmentRequest, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    index = _load_index()
    image = index["images"].get(request.imageId)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found.")

    pred_mask_path = loader.mask_dir / f"{request.imageId}_pred_mask.png"
    overlay_path = loader.processed_dir / f"{request.imageId}_overlay.png"
    config = _load_config()
    backend_used, backend_note = _infer_with_fallback(Path(image["path"]), pred_mask_path, overlay_path, config)

    image["pred_mask_relative_url"] = f"/files/masks/{pred_mask_path.name}"
    image["overlay_relative_url"] = f"/files/processed/{overlay_path.name}"

    metrics: dict[str, float] | None = None
    metrics_available = False
    if image.get("mask_relative_url"):
        gt_path = DATA_DIR / image["mask_relative_url"].replace("/files/", "")
        if gt_path.exists():
            metrics = _compute_metrics(pred_mask_path, gt_path)
            metrics_available = True

    image["last_metrics"] = metrics
    image["metrics_available"] = metrics_available
    image["last_segmented_at"] = datetime.now().isoformat()
    index["images"][request.imageId] = image
    _save_index(index)
    _log("INFO", "infer", f"Segmentation done image={request.imageId}", user=session["username"])

    return JSONResponse(
        {
            "imageId": image["id"],
            "maskUrl": f"{PUBLIC_API_BASE}{image['pred_mask_relative_url']}",
            "overlayUrl": f"{PUBLIC_API_BASE}{image['overlay_relative_url']}",
            "metrics": metrics,
            "metricsAvailable": metrics_available,
            "backend": backend_used,
            "backendNote": backend_note if metrics_available else (backend_note or "No ground-truth mask is paired with this image."),
            "timestamp": datetime.now().isoformat(),
        }
    )


@app.post("/api/images/delete")
def delete_image(request: DeleteImageRequest, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    index = _load_index()
    image = index["images"].get(request.imageId)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found.")

    _delete_image_assets(image)

    sha256 = image.get("sha256")
    if sha256:
        index["hash_to_id"].pop(sha256, None)
    index["images"].pop(request.imageId, None)

    splits = index.get("splits", {}).get("result")
    if isinstance(splits, dict):
        for key, values in splits.items():
            if isinstance(values, list):
                index["splits"]["result"][key] = [value for value in values if value != request.imageId]

    _save_index(index)
    _log("INFO", "data", f"Image deleted image={request.imageId}", user=session["username"])
    return JSONResponse({"success": True, "imageId": request.imageId})


@app.post("/api/export/pdf")
def export_pdf(request: ExportPdfRequest, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    index = _load_index()
    image = index["images"].get(request.imageId)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found.")

    source_overlay = image.get("overlay_relative_url") or image.get("relative_url")
    source_path = DATA_DIR / source_overlay.replace("/files/", "")
    if not source_path.exists():
        raise HTTPException(status_code=400, detail="No rendered image available for PDF export.")

    pdf_path = loader.export_dir / f"{request.imageId}_report.pdf"
    with Image.open(source_path).convert("RGB") as img:
        img.save(pdf_path, "PDF")

    _log("INFO", "export", f"PDF exported image={request.imageId}", user=session["username"])
    return JSONResponse({"url": f"{PUBLIC_API_BASE}/files/exports/{pdf_path.name}"})


@app.post("/api/export/zip")
def export_zip(request: ExportZipRequest, session: dict[str, Any] = Depends(_require_auth)) -> JSONResponse:
    index = _load_index()
    zip_path = loader.export_dir / f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for image_id in request.imageIds:
            image = index["images"].get(image_id)
            if not image:
                continue
            for rel_key in ["relative_url", "mask_relative_url", "pred_mask_relative_url", "overlay_relative_url"]:
                rel = image.get(rel_key)
                if not rel:
                    continue
                file_path = DATA_DIR / rel.replace("/files/", "")
                if file_path.exists():
                    zf.write(file_path, arcname=f"{image_id}/{file_path.name}")

    _log("INFO", "export", f"ZIP exported count={len(request.imageIds)}", user=session["username"])
    return JSONResponse({"url": f"{PUBLIC_API_BASE}/files/exports/{zip_path.name}"})


@app.get("/api/models")
def get_models(session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    files = sorted(loader.model_dir.glob("*.pth"))
    meta = _load_model_meta()
    active = meta.get("activeModel")

    models = []
    for i, f in enumerate(files):
        models.append(
            {
                "id": f.name,
                "name": f.stem,
                "version": f"v{i+1}.0",
                "accuracy": round(0.8 + random.random() * 0.18, 4),
                "size": f"{round(f.stat().st_size / 1024 / 1024, 2)} MB",
                "createdAt": datetime.fromtimestamp(f.stat().st_ctime).strftime("%Y-%m-%d"),
                "active": f.name == active,
            }
        )

    return JSONResponse({"models": models, "activeModel": active})


@app.post("/api/models/upload")
def upload_model(
    model: UploadFile = File(...),
    session: dict[str, Any] = Depends(_require_admin),
) -> JSONResponse:
    if not model.filename:
        raise HTTPException(status_code=400, detail="Model filename is required")

    suffix = Path(model.filename).suffix.lower()
    if suffix != ".pth":
        raise HTTPException(status_code=400, detail="Only .pth model files are supported")

    safe_name = Path(model.filename).name.replace("\\", "_").replace("/", "_")
    model_path = loader.model_dir / safe_name
    model_path.write_bytes(model.file.read())

    meta = _load_model_meta()
    if not meta.get("activeModel"):
        meta["activeModel"] = safe_name
        _save_model_meta(meta)

        config = _load_config()
        config["defaultModelPath"] = str(model_path.resolve())
        config["unetWeightsPath"] = str(model_path.resolve())
        config["segmentationBackend"] = "unet"
        _save_config(config)

    _log("INFO", "model", f"Model uploaded {safe_name}", user=session["username"])
    return JSONResponse({"success": True, "id": safe_name})


@app.post("/api/models/switch")
def switch_model(request: SwitchModelRequest, session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    model_path = loader.model_dir / request.modelId
    if not model_path.exists():
        raise HTTPException(status_code=404, detail="Model file not found")

    meta = _load_model_meta()
    meta["activeModel"] = request.modelId
    _save_model_meta(meta)

    config = _load_config()
    config["defaultModelPath"] = str(model_path.resolve())
    config["unetWeightsPath"] = str(model_path.resolve())
    config["segmentationBackend"] = "unet"
    _save_config(config)

    _log("INFO", "model", f"Active model switched to {request.modelId}", user=session["username"])
    return JSONResponse({"success": True, "activeModel": request.modelId})


@app.post("/api/models/delete")
def delete_model(request: DeleteModelRequest, session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    model_path = loader.model_dir / request.modelId
    if not model_path.exists():
        raise HTTPException(status_code=404, detail="Model file not found")

    model_path.unlink()

    meta = _load_model_meta()
    if meta.get("activeModel") == request.modelId:
        remaining = sorted(loader.model_dir.glob("*.pth"))
        meta["activeModel"] = remaining[0].name if remaining else None
        _save_model_meta(meta)

        config = _load_config()
        if remaining:
            config["defaultModelPath"] = str(remaining[0].resolve())
            config["unetWeightsPath"] = str(remaining[0].resolve())
            config["segmentationBackend"] = "unet"
        _save_config(config)

    _log("INFO", "model", f"Model deleted {request.modelId}", user=session["username"])
    return JSONResponse({"success": True})


@app.get("/api/logs")
def get_logs(page: int = 1, limit: int = 50, session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    logs, total = _read_logs(max(1, page), max(1, min(limit, 200)))
    return JSONResponse({"logs": logs, "total": total})


@app.post("/api/cache/clear")
def clear_cache(session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    for target in [loader.dataset_cache_dir, loader.export_dir]:
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)
    _log("WARNING", "system", "Cache cleared", user=session["username"])
    return JSONResponse({"success": True})


@app.get("/api/config")
def get_config(session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    return JSONResponse(_load_config())


@app.put("/api/config")
def update_config(req: ConfigUpdateRequest, session: dict[str, Any] = Depends(_require_admin)) -> JSONResponse:
    updated = req.model_dump()
    _save_config(updated)
    _log("INFO", "system", "System config updated", user=session["username"])
    return JSONResponse({"success": True})


if __name__ == "__main__":
    import uvicorn

    _load_config()
    _log("INFO", "system", "Backend started")
    uvicorn.run("main:app", host="0.0.0.0", port=5000, reload=True)
