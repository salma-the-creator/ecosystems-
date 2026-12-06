"""Gradio web UI for the waste-detection app.

Run:
    python app.py

Then open http://127.0.0.1:7860 in your browser, upload an aerial image,
and click "Detect".

Note: inference still runs on Roboflow's hosted API (cloud) -- the
uploaded image is sent to Roboflow's servers over the internet.
"""

import gradio as gr

import config
from src.detector import detect, DetectionError


def run_detection(image_path: str | None):
    """Gradio callback: run detection on the uploaded image."""
    if not image_path:
        return None, "Please upload an image first."

    try:
        config.validate()
    except config.ConfigError as exc:
        return None, f"Configuration error: {exc}"

    try:
        count, out_path = detect(image_path)
    except DetectionError as exc:
        return None, f"Error: {exc}"

    message = f"{count} detection(s). Saved to: {out_path}"
    return str(out_path), message


def build_ui() -> gr.Blocks:
    model_label = config.ROBOFLOW_MODEL_ID or "(not set -- check .env)"
    with gr.Blocks(title="Waste Detection") as demo:
        gr.Markdown(
            "# Aerial Dumping-Site Detection\n"
            f"Model: `{model_label}` -- hosted Roboflow API "
            "(cloud inference; your image is sent to Roboflow's servers)."
        )
        with gr.Row():
            input_image = gr.Image(
                type="filepath", label="Upload aerial image"
            )
            output_image = gr.Image(label="Detections")
        status = gr.Textbox(label="Status", interactive=False)
        button = gr.Button("Detect", variant="primary")
        button.click(
            run_detection,
            inputs=input_image,
            outputs=[output_image, status],
        )
    return demo


if __name__ == "__main__":
    build_ui().launch()
