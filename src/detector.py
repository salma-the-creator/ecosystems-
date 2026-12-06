"""Dumping-site detection using the hosted Roboflow inference API.

IMPORTANT: this uses Roboflow's CLOUD inference endpoint
(https://serverless.roboflow.com). Images are sent over the internet to
Roboflow's servers. An API key and an internet connection are required;
the model does NOT run locally.
"""

from pathlib import Path

import cv2
from inference_sdk import InferenceHTTPClient, InferenceConfiguration

import config

OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"

# Roboflow object-detection predictions give the box centre (x, y) plus
# width and height -- not corner coordinates.


class DetectionError(Exception):
    """Raised when image loading, inference, or annotation fails."""


def _make_client() -> InferenceHTTPClient:
    """Build the hosted-inference client with the configured API key."""
    client = InferenceHTTPClient(
        api_url=config.ROBOFLOW_API_URL,
        api_key=config.ROBOFLOW_API_KEY,
    )
    return client.configure(
        InferenceConfiguration(api_key_transport="header")
    )


def _load_image(image_path: Path):
    """Read an image with OpenCV, with friendly errors."""
    if not image_path.is_file():
        raise DetectionError(f"Image not found: {image_path}")

    image = cv2.imread(str(image_path))
    if image is None:
        raise DetectionError(
            f"OpenCV could not read {image_path}. "
            "Is it a valid image file (jpg, png, ...)?"
        )
    return image


def _run_inference(image_path: Path) -> dict:
    """Send the image to the hosted Roboflow API and return the result."""
    client = _make_client()
    try:
        return client.infer(str(image_path), model_id=config.ROBOFLOW_MODEL_ID)
    except Exception as exc:
        message = str(exc)
        # Never leak the API key into an error message.
        if config.ROBOFLOW_API_KEY:
            message = message.replace(config.ROBOFLOW_API_KEY, "***")

        hint = ""
        lower = message.lower()
        if "401" in message or "403" in message or "unauthorized" in lower or "forbidden" in lower:
            hint = " Check that your Roboflow API key in .env is correct."
        elif "404" in message or "not found" in lower:
            hint = (
                f" Check that ROBOFLOW_MODEL_ID ('{config.ROBOFLOW_MODEL_ID}') "
                "matches the value on the model's Deploy page."
            )
        elif "timeout" in lower or "connection" in lower or "resolve" in lower:
            hint = " Check your internet connection -- this is a cloud API."

        raise DetectionError(f"Roboflow inference failed.{hint} Details: {message}") from exc


def _draw_predictions(image, predictions: list) -> int:
    """Draw bounding boxes + labels. Returns the number of boxes drawn."""
    img_height, img_width = image.shape[:2]
    drawn = 0

    for pred in predictions:
        try:
            cx = float(pred["x"])
            cy = float(pred["y"])
            w = float(pred["width"])
            h = float(pred["height"])
        except (KeyError, TypeError, ValueError):
            continue  # Skip malformed predictions rather than crashing.

        if w <= 0 or h <= 0:
            continue

        # Convert centre-based coordinates to corner coordinates.
        x1 = int(cx - w / 2)
        y1 = int(cy - h / 2)
        x2 = int(cx + w / 2)
        y2 = int(cy + h / 2)

        # Skip boxes that are completely outside the image.
        if x2 < 0 or y2 < 0 or x1 >= img_width or y1 >= img_height:
            continue

        # Clip partially out-of-bounds boxes to the image edges.
        x1 = max(0, min(x1, img_width - 1))
        y1 = max(0, min(y1, img_height - 1))
        x2 = max(0, min(x2, img_width - 1))
        y2 = max(0, min(y2, img_height - 1))

        label = str(pred.get("class", "detection"))
        confidence = pred.get("confidence")
        if isinstance(confidence, (int, float)):
            label = f"{label} {confidence * 100:.0f}%"

        cv2.rectangle(image, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(
            image,
            label,
            (x1, max(y1 - 8, 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2,
        )
        drawn += 1

    return drawn


def detect(image_path: str) -> tuple[int, Path]:
    """Run detection on one image and save an annotated copy.

    Args:
        image_path: Path to the input image.

    Returns:
        A tuple of (number of detections drawn, output image path).
    """
    src_path = Path(image_path)
    image = _load_image(src_path)

    result = _run_inference(src_path)
    predictions = result.get("predictions") or []
    if not isinstance(predictions, list):
        predictions = []

    count = _draw_predictions(image, predictions)

    OUTPUTS_DIR.mkdir(exist_ok=True)
    out_path = OUTPUTS_DIR / f"{src_path.stem}_detected{src_path.suffix or '.jpg'}"
    if not cv2.imwrite(str(out_path), image):
        raise DetectionError(f"Could not save annotated image to {out_path}")

    return count, out_path
