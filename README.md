# Waste Detection

Detect illegal dumping sites in aerial images using the
[Roboflow "Aerial Dumping Sites" model](https://universe.roboflow.com/object-detection-of-illegal-dumping-sites/aerial-dumping-sites).

You supply an aerial image, run one command, and get back an annotated
copy with bounding boxes, class labels, and confidence scores.

## Project architecture

``` text
waste-detection/
├── manage.py                 # Django entry point (DumpSight AI web app)
├── ecoscan/                  # Django settings / urls
├── detections/               # Django app: models, views, templates, tests
├── src/detector.py           # Roboflow hosted inference + annotation
├── config.py                 # .env loading + validation
├── main.py                   # CLI entry point
├── app.py                    # Gradio web UI (simple alternative)
├── images/                   # put aerial test images here
├── outputs/                  # annotated results from the CLI / Gradio
├── validation/               # validation report and harness
├── .env.example              # secrets template (copy to .env)
├── requirements.txt          # pip dependencies
└── venv/                     # Python 3.11 environment (not committed)
```

## What this project does NOT do (yet)

- It does **not** run offline. Inference is hosted by Roboflow -- your
  image is sent over the internet to Roboflow's servers, and the result
  comes back. Installing `inference-sdk` does **not** download the model.
- It does not train or fine-tune anything.
- A fully local/offline version would be a separate phase: it requires
  downloadable model weights (if the model owner provides them, or a
  compatible retrained model) plus a matching local runtime.

## Setup (Windows, Python 3.11)

All commands are run in **CMD or PowerShell** from the project folder
(`C:\Users\tamda\OneDrive\Desktop\waste-detection`).

### 1. Check the Python version

``` cmd
python --version
```

You should see `Python 3.11.x`. The virtual environment in this project
was created with Python 3.11 -- if it ever gets broken or points at a
different version, recreate it with `py -3.11 -m venv venv`.

### 2. Activate the virtual environment

CMD:

``` cmd
venv\Scripts\activate
```

PowerShell:

``` powershell
venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` cmd
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Get your Roboflow API key and model ID

- **API key**: sign in at https://app.roboflow.com, open your workspace,
  and copy your API key (Workspace settings -> API Keys, or the "Use this
  model" / Deploy section on the Universe page).
- **Model ID**: on the model's Universe page, open **Deploy Model** /
  the code snippets and note the `model_id` value. At the time of
  writing the page shows `aerial-dumping-sites/3` -- confirm it yourself.

### 5. Configure `.env`

``` cmd
.............................
```

Then edit `.env` and fill in the real values:
.............................

### 6. Add a test image

Put a real aerial image (`.jpg`, `.png`, ...) into the `images\` folder.

## Run the detection

### Web UI (easiest for testing)

``` cmd
python app.py
```

Then open http://127.0.0.1:7860 in your browser, upload an aerial image,
and click **Detect**. The annotated result appears next to your upload.

### Command line

``` cmd
python main.py images\your_image.jpg
```

The annotated result is saved to `outputs\your_image_detected.jpg` --
the original image is not modified. The console prints the model ID,
the detection count, and the exact output path.

## Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| `python` opens the Store or a wrong version runs | Activate `venv` first; check `python --version` and `where python` |
| `ROBOFLOW_API_KEY is not set` | `.env` missing or key not pasted -- copy `.env.example` to `.env` |
| 401 / 403 / unauthorized | Wrong or revoked API key in `.env` |
| 404 / model not found | Wrong `ROBOFLOW_MODEL_ID` -- confirm `project/version` on the Deploy page |
| Connection / timeout errors | No internet -- this is a cloud API, it cannot work offline |
| `Image not found` | Check the path, e.g. `python main.py images\test.jpg` |
| `OpenCV could not read ...` | File is not a readable image |

## Security

**Never share your `.env` file or commit it anywhere** -- it contains your
secret API key. `.env` is already listed in `.gitignore`. If your key
leaks, revoke it in Roboflow and generate a new one.

## Validation

A validation pass over the existing app (audit of `outputs/`, end-to-end
runs with real and invalid images, raw API response capture, and a common
result format) lives in `validation/`:

- `validation/REPORT.md` — findings, test matrix, limitations
- `validation/result_format.md` — shared detection-result schema
- `validation/run_validation.py` — re-runnable harness
- `validation/results/`, `validation/screenshots/` — captured evidence

## Reference

- Roboflow model: https://universe.roboflow.com/object-detection-of-illegal-dumping-sites/aerial-dumping-sites

## DumpSight AI web app (Django)

A full web interface (dashboard, analyze, map, history) built with Django,
using the DumpSight AI design system. It reuses `src/detector.py` unchanged:
the same hosted Roboflow model, called once per image.

``` cmd
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin
python manage.py runserver
```

Open http://127.0.0.1:8000.

| Page | URL | What it does |
| --- | --- | --- |
| Landing | `/` | Overview and global stats |
| Dashboard | `/dashboard/` | KPIs, 30-day activity chart, sites by status |
| Analyze | `/analyze/` | Batch upload, confidence threshold, optional GPS |
| Analysis | `/analysis/<id>/` | Original vs annotated image, detections, status follow-up, JSON export |
| Map | `/map/` | Leaflet map of geolocated sites, coloured by severity |
| History | `/history/` | Search/filter past analyses, CSV export |
| Admin | `/admin/` | Django admin for analyses and detections |

GPS comes from the form, or is read from the image EXIF if left empty.
Uploaded and annotated images are stored in `media/`, data in `db.sqlite3`.

Run the tests (Roboflow is mocked, no API calls):

``` cmd
python manage.py test detections
```
