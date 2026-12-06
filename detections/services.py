"""Glue between Django and the existing detector in src/detector.py.

The detector module is reused AS-IS (no changes). We call its building
blocks (load -> hosted inference -> draw) once, so we get both the
annotated image and the raw predictions from a single API call.
"""
from __future__ import annotations

import io
import logging
from pathlib import Path

import cv2
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image

import config
from src import detector
from src.detector import DetectionError

from .models import Analysis, Detection

log = logging.getLogger(__name__)


class AnalysisError(Exception):
    """Error shown to the user. `kind` picks the banner style."""

    def __init__(self, message: str, kind: str = "error"):
        super().__init__(message)
        self.kind = kind  # "config" | "offline" | "invalid" | "error"


def _valid_prediction(pred) -> bool:
    if not isinstance(pred, dict):
        return False
    try:
        float(pred["x"]), float(pred["y"])
        return float(pred["width"]) > 0 and float(pred["height"]) > 0
    except (KeyError, TypeError, ValueError):
        return False


def _confidence(pred) -> float:
    try:
        return float(pred.get("confidence", 0))
    except (TypeError, ValueError):
        return 0.0


def _gps_from_exif(path: Path):
    """Return (lat, lon) from EXIF GPS tags, or (None, None)."""
    try:
        with Image.open(path) as img:
            gps = img.getexif().get_ifd(0x8825)
    except Exception:
        return None, None
    if not gps or 2 not in gps or 4 not in gps:
        return None, None

    def to_deg(values, ref):
        d, m, s = (float(v) for v in values)
        deg = d + m / 60 + s / 3600
        return -deg if ref in ("S", "W") else deg

    try:
        lat = to_deg(gps[2], gps.get(1, "N"))
        lon = to_deg(gps[4], gps.get(3, "E"))
    except Exception:
        return None, None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None, None
    return round(lat, 6), round(lon, 6)


def classify_error(exc: Exception) -> str:
    msg = str(exc).lower()
    if "internet connection" in msg or "timeout" in msg or "connection" in msg:
        return "offline"
    if "could not read" in msg or "image not found" in msg:
        return "invalid"
    return "error"


def run_analysis(
    upload,
    threshold: float = 0.4,
    latitude: float | None = None,
    longitude: float | None = None,
    location_name: str = "",
    notes: str = "",
) -> Analysis:
    """Save the upload, run detection, store annotated image + detections."""
    try:
        config.validate()
    except config.ConfigError:
        raise AnalysisError(
            "Roboflow is not configured. Set ROBOFLOW_API_KEY and "
            "ROBOFLOW_MODEL_ID in your .env file.",
            kind="config",
        )

    analysis = Analysis(
        original_name=Path(upload.name).name[:255],
        threshold=threshold,
        model_id=config.ROBOFLOW_MODEL_ID,
        latitude=latitude,
        longitude=longitude,
        location_name=location_name,
        notes=notes,
    )
    analysis.image.save(upload.name, upload, save=False)
    src_path = Path(analysis.image.path)

    try:
        image = detector._load_image(src_path)
        result = detector._run_inference(src_path)
    except DetectionError as exc:
        analysis.image.delete(save=False)
        raise AnalysisError(str(exc), kind=classify_error(exc)) from exc

    if not isinstance(result, dict):
        result = {}
    predictions = result.get("predictions") or []
    if not isinstance(predictions, list):
        predictions = []
    kept = [p for p in predictions if _valid_prediction(p) and _confidence(p) >= threshold]

    detector._draw_predictions(image, kept)

    height, width = image.shape[:2]
    suffix = src_path.suffix.lower() or ".jpg"
    if suffix not in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
        suffix = ".jpg"
    ok, buf = cv2.imencode(suffix, image)
    if not ok:
        analysis.image.delete(save=False)
        raise AnalysisError("Could not encode the annotated image.")

    if analysis.latitude is None or analysis.longitude is None:
        lat, lon = _gps_from_exif(src_path)
        if lat is not None:
            analysis.latitude, analysis.longitude = lat, lon

    confidences = [_confidence(p) for p in kept]
    analysis.image_width = width
    analysis.image_height = height
    analysis.detection_count = len(kept)
    analysis.max_confidence = max(confidences) if confidences else None
    analysis.avg_confidence = sum(confidences) / len(confidences) if confidences else None
    analysis.raw_result = result
    if not kept:
        analysis.status = Analysis.Status.DISMISSED

    with transaction.atomic():
        analysis.annotated_image.save(
            f"{src_path.stem}_detected{suffix}", ContentFile(buf.tobytes()), save=False
        )
        analysis.save()
        Detection.objects.bulk_create(
            [
                Detection(
                    analysis=analysis,
                    class_name=str(p.get("class", "detection"))[:120],
                    confidence=_confidence(p),
                    x_center=float(p["x"]),
                    y_center=float(p["y"]),
                    width=float(p["width"]),
                    height=float(p["height"]),
                )
                for p in kept
            ]
        )
    return analysis
