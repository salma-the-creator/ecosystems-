"""Command-line entry point for hosted Roboflow waste detection.

Usage:
    python main.py images\\test.jpg
"""

import sys

import config
from src.detector import detect, DetectionError

USAGE = """\
Waste detection via the hosted Roboflow API (cloud inference: the image
is sent to Roboflow's servers; an internet connection is required).

Usage:
    python main.py <path-to-image>

Example:
    python main.py images\\test.jpg

Put an aerial image in the images\\ folder, copy .env.example to .env,
and fill in your Roboflow API key and model ID.
"""


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "/?"):
        print(USAGE)
        return 0 if len(sys.argv) >= 2 else 1

    try:
        config.validate()
    except config.ConfigError:
        return 1

    image_path = sys.argv[1]
    print(f"Model: {config.ROBOFLOW_MODEL_ID} (hosted Roboflow inference)")
    print(f"Running detection on: {image_path}")

    try:
        count, out_path = detect(image_path)
    except DetectionError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Detections: {count}")
    print(f"Annotated image saved to: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
