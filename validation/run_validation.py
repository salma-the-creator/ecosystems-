"""Validation harness: runs real images through the existing detector and
saves the raw Roboflow API response next to the annotated output.

Run from the project root:
    venv\\Scripts\\python validation\\run_validation.py <image> [<image> ...]
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from inference_sdk import InferenceHTTPClient, InferenceConfiguration
from src.detector import detect, DetectionError

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def raw_infer(image_path: str) -> dict:
    client = InferenceHTTPClient(
        api_url=config.ROBOFLOW_API_URL, api_key=config.ROBOFLOW_API_KEY
    ).configure(InferenceConfiguration(api_key_transport="header"))
    return client.infer(image_path, model_id=config.ROBOFLOW_MODEL_ID)


def validate_one(image_path: str) -> dict:
    record = {
        "image": image_path,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "engine": f"roboflow-hosted:{config.ROBOFLOW_MODEL_ID}",
    }
    try:
        result = raw_infer(image_path)
        record["raw_response"] = result
        record["predictions"] = result.get("predictions") or []

        count, out_path = detect(image_path)
        record["annotated_output"] = str(out_path)
        record["drawn_count"] = count
        record["status"] = "ok"
    except DetectionError as exc:
        record["status"] = "detector_error"
        record["error"] = str(exc)
    except Exception as exc:
        record["status"] = "api_error"
        record["error"] = str(exc)
    return record


def main() -> int:
    RESULTS_DIR.mkdir(exist_ok=True)
    for image_path in sys.argv[1:]:
        record = validate_one(image_path)
        name = Path(image_path).stem + ".json"
        out = RESULTS_DIR / name
        out.write_text(json.dumps(record, indent=2), encoding="utf-8")
        print(f"{image_path}: status={record['status']} "
              f"predictions={len(record.get('predictions', []))} "
              f"drawn={record.get('drawn_count', '-')} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
