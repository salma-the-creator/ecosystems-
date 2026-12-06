# AI Agent Task: Set Up the Waste Detection Project

## Objective

Set up a working Python project on this Windows PC to test the Roboflow
**Aerial Dumping Sites** object-detection model.

Project location:

``` text
C:\Users\tamda\OneDrive\Desktop\waste-detection
```

Roboflow dataset page:

https://universe.roboflow.com/object-detection-of-illegal-dumping-sites/aerial-dumping-sites

Related GitHub project (reference only; do not merge its code into this
project without explaining why):

https://github.com/GISLab-ELTE/WasteDetection

The immediate milestone is simple: the user supplies an aerial image,
runs one command, and receives an annotated image showing detected
dumping sites and confidence scores.

## Important constraints

1.  **Inspect the existing project folder before changing anything.**
    Preserve useful existing files. Do not delete the whole project or
    recreate the virtual environment unless necessary and after
    explaining why.

2.  The user has installed Python **3.11.9** for this project. The old
    virtual environment was created with Python 3.14.7 and must not be
    reused. Check the active interpreter:

    ``` cmd
    python --version
    where python
    ```

    If the current `venv` uses Python 3.14, recreate only that
    environment using:

    ``` cmd
    deactivate
    rmdir /s /q venv
    py -3.11 -m venv venv
    venv\Scripts\activate
    ```

    Run these commands only from the project root and only if the
    inspection confirms the environment is wrong.

3.  Use `inference-sdk` for the hosted Roboflow inference API. Do
    **not** install the unrelated package named `inference` just to use
    `InferenceHTTPClient`.

4.  Do not assume the Roboflow model version is `3`. Verify the actual
    model ID/version from the project's **Deploy Model** page or ask the
    user to provide it. Put the confirmed value in configuration, not
    scattered throughout the code.

5.  The Roboflow SDK running on this PC does **not** mean the model runs
    offline. Hosted inference requires internet and sends the image to
    the Roboflow service. Clearly label this as cloud inference.

6.  Never hardcode, print, commit, or expose the Roboflow API key. Read
    it from `.env` (or an environment variable). Add `.env` to
    `.gitignore`.

7.  Do not invent successful prediction results, model accuracy,
    detection counts, model weights, or dataset details.

8.  Do not download or train another model unless the user explicitly
    asks. First make the hosted inference test work.

9.  Use beginner-friendly instructions and Windows
    CMD/PowerShell-compatible commands. Avoid unnecessary dependencies
    and complicated architecture.

## Required project structure

Create or adapt this structure:

``` text
waste-detection/
├── images/
│   └── .gitkeep
├── outputs/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   └── detector.py
├── .env.example
├── .gitignore
├── config.py
├── main.py
├── requirements.txt
└── README.md
```

Do not create a fake `images/test.jpg`. Tell the user to place a real
aerial image there.

## Dependencies

Create `requirements.txt` with only the dependencies actually used,
initially:

``` text
inference-sdk
opencv-python
python-dotenv
```

Install with the active virtual environment:

``` cmd
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If installation fails, diagnose the exact error and interpreter before
trying random package versions. Do not silently pin arbitrary versions.

## Configuration

Create `.env.example`:

``` dotenv
ROBOFLOW_API_KEY=put_your_key_here
ROBOFLOW_MODEL_ID=replace_with_confirmed_model_id
```

Create `.gitignore` containing at least:

``` gitignore
venv/
.venv/
__pycache__/
*.py[cod]
.env
outputs/*
!outputs/.gitkeep
images/*
!images/.gitkeep
```

Create `config.py` to load `.env` using `python-dotenv`, validate that
`ROBOFLOW_API_KEY` and `ROBOFLOW_MODEL_ID` are set, and provide clear
actionable error messages. Do not include a real API key in any
generated file.

## Detector implementation

Create `src/detector.py` with a small, readable implementation that:

-   Uses `InferenceHTTPClient` from `inference_sdk`.

-   Uses the configured Roboflow API key and model ID.

-   Accepts an image path.

-   Checks that the file exists and OpenCV can read it.

-   Calls the hosted inference endpoint:

    ``` python
    result = client.infer(image_path, model_id=MODEL_ID)
    ```

-   Handles API/network/authentication/model-ID errors with useful
    messages. Do not expose the API key in errors or logs.

-   Reads the returned `predictions` safely.

-   Draws a bounding box for each prediction using its `x`, `y`,
    `width`, and `height` values (Roboflow object-detection coordinates
    are center-based).

-   Labels each box with the predicted class and confidence percentage.

-   Saves the annotated image in `outputs/`, preserving the original
    image.

-   Returns or reports the number of detections.

-   Handles zero detections without crashing and still saves the output
    image.

-   Validates coordinates and avoids drawing invalid boxes outside the
    image.

Use clear type hints and docstrings where helpful. Keep the code
beginner-readable.

## Command-line entry point

Create `main.py` so the user can run:

``` cmd
python main.py images\test.jpg
```

Requirements:

-   If no image path is supplied, show concise usage instructions.
-   Use the supplied path rather than a hardcoded test filename.
-   Print the model ID being used, but never the API key.
-   Print the number of detections and the exact output path.
-   Exit cleanly with a useful error message if configuration, image, or
    inference fails.
-   Do not print a fabricated example result as if it were real.

## README instructions

Write a clear `README.md` covering:

1.  What this project does.
2.  What it does not do yet.
3.  Difference between local Python application and cloud-hosted
    Roboflow inference.
4.  Python 3.11 setup on Windows.
5.  Virtual environment activation.
6.  Installing dependencies.
7.  How to obtain the Roboflow API key and confirm the model ID/version
    from the Roboflow Deploy page.
8.  Copy `.env.example` to `.env` and fill in the values.
9.  Put a real aerial image in `images/`.
10. Run the detection command.
11. Find the annotated result in `outputs/`.
12. Common troubleshooting: wrong Python version, missing API key, wrong
    model ID/version, internet/API errors, invalid image path.
13. Security warning not to share `.env` or commit the API key.

Do not claim the project is fully offline.

## Validation checklist

After creating the files:

1.  Confirm the active interpreter is Python 3.11.x:

    ``` cmd
    python --version
    ```

2.  Confirm imports work:

    ``` cmd
    python -c "from inference_sdk import InferenceHTTPClient; import cv2; from dotenv import load_dotenv; print('Dependencies OK')"
    ```

3.  Confirm the project starts and displays usage when no image is
    supplied:

    ``` cmd
    python main.py
    ```

4.  Do not attempt a real API call until the user has supplied a valid
    API key, confirmed model ID, and a real test image.

5.  If those are available, run one real test and report the actual
    result and output path.

6.  Summarize every file created or modified and list any remaining
    action the user must perform.

## Future phase --- do not implement yet

After the first hosted inference test succeeds, explain the next
separate phase for **fully local/offline inference**. This requires
obtaining model weights in a supported format (if the model owner makes
them downloadable or exporting/retraining a compatible model),
installing the matching runtime, and testing the weights locally. Do not
imply that installing `inference-sdk` downloads the model weights or
enables offline inference.

The ELTE GitHub repository is a separate multispectral/geospatial
waste-detection implementation. Treat it as a possible later
research/reference component, not as the source of the Roboflow model
unless verified.
