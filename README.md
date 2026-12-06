# Waste Detection

Detect illegal dumping sites in aerial images using the
[Roboflow "Aerial Dumping Sites" model](https://universe.roboflow.com/object-detection-of-illegal-dumping-sites/aerial-dumping-sites).

You supply an aerial image, run one command, and get back an annotated
copy with bounding boxes, class labels, and confidence scores.

## Project architecture

This repository contains **two independent waste-detection approaches**.
They are deliberately kept separate — there is no integration between
them yet.

``` text
waste-detection/
├── images/                   # Roboflow: put aerial test images here
├── outputs/                  # Roboflow: annotated results land here
├── app.py                    # Roboflow: Gradio web UI
├── main.py                   # Roboflow: CLI entry point
├── config.py                 # Roboflow: .env loading + validation
├── src/detector.py           # Roboflow: hosted inference + annotation
├── .env.example              # Roboflow: secrets template (copy to .env)
├── requirements.txt          # Roboflow: pip dependencies
├── venv/                     # Roboflow environment (Python 3.11, pip)
├── venv-elte/                # ELTE test environment (numpy only)
└── third_party/
    └── WasteDetection/       # ELTE repo (cloned, unmodified)
        ├── model/            #   shared detection core (RF + U-Net, indices)
        ├── desktop_app/      #   tkinter GUI for local multispectral images
        ├── server_app/       #   satellite download + classify pipeline
        ├── web_app/          #   Flask backend + OpenLayers frontend
        ├── notebooks/        #   training / evaluation notebooks
        └── unit_tests/       #   unittest suite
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
copy .env.example .env
```

Then edit `.env` and fill in the real values:

``` dotenv
ROBOFLOW_API_KEY=your_real_key_here
ROBOFLOW_MODEL_ID=aerial-dumping-sites/3
```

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

## ELTE WasteDetection (`third_party/WasteDetection`)

A research system from Eötvös Loránd University (ELTE) for detecting
plastic waste in **multispectral satellite imagery**:
<https://github.com/GISLab-ELTE/WasteDetection>

Cloned unmodified into `third_party/WasteDetection/` for reference and
later evaluation. It is **not** wired into the Roboflow app.

### How it differs from our Roboflow app

| | Our app (`src/`, `main.py`, `app.py`) | ELTE (`third_party/WasteDetection`) |
| --- | --- | --- |
| Input | Ordinary RGB aerial photo (`.jpg`, `.png`) | Multispectral GeoTIFF, >= 4 bands: Blue, Green, Red, NIR (optionally SWIR, UDM2 cloud mask) |
| Model | Roboflow hosted object detection | Local Random Forest + U-Net pixel classifiers |
| Runs | Cloud — image sent to Roboflow's servers | Fully local **once deps + model file exist** |
| Output | Annotated image + confidence labels | Classified GeoTIFF + probability heatmaps + area estimates |
| Python env | `venv` — pip, Python 3.11 | Conda env — Python 3.8, GDAL, rasterio, PyTorch, scikit-learn (see its `environment.yml` files) |
| API keys | Roboflow API key | Planet API + SentinelHub OAuth (server_app only); none needed for desktop_app |
| Status | Working end-to-end | Cloned; **pretrained model file missing** (see below) |

### ELTE components and which matters to us

- **`desktop_app/` — most relevant.** A tkinter GUI that runs the same
  single-image workflow as our app: load a local image, classify it,
  view results. Supports three tasks: hot-spot (illegal dump)
  detection, floating river-waste detection, and washed-up waste
  change detection between two images.
- **`model/`** — shared library used by all components: spectral index
  calculation (PI, NDVI, NDWI, RNDVI, SR, APWI, MNDBI, API), Random
  Forest and U-Net classifiers, GDAL raster utilities.
- **`server_app/`** — continuous monitoring pipeline that downloads
  PlanetScope / Sentinel-2 scenes via the Planet and SentinelHub APIs
  (paid credentials) and classifies them. Not relevant to our
  single-image use case.
- **`web_app/`** — full dashboard: Flask backend + PostGIS + OpenLayers
  frontend + Hungarian flood-forecast API. Infrastructure-heavy; not
  relevant now.
- **`notebooks/`** — model training/evaluation notebooks.
- **`unit_tests/`** — unittest suite for the model package.

### ELTE input requirements (why a phone photo won't work)

The classifiers are pixel-level spectral classifiers — they need
**reflectance bands beyond visible light**, not a colour picture:

- Minimum **4 bands in one GeoTIFF**: Blue, Green, Red, **Near-Infrared
  (NIR)**. Supported sources: PlanetScope (4-band, ~3 m/px) and
  Sentinel-2 (10 m/px); band indices are configured per satellite in
  `config.sample.json` (`planetscope_*` / `sentinel_2_*` keys).
- Optional SWIR band enables more indices (MNDBI, API). Optional Planet
  UDM2 file enables cloud masking.
- The image should be georeferenced — results are written back as
  GeoTIFFs and used to estimate polluted-area size from pixel size
  (3 m PlanetScope / 10 m Sentinel-2).
- "Washed up" mode needs **two images** of the same area at different
  times (before/after) to detect change.

### Known blocker: pretrained model file

`desktop_app/clf/random_forest_model.sav` is stored via Git LFS, but the
upstream repo's **LFS bandwidth budget is exhausted**, so the file did
not download — `desktop_app/clf/` is empty. The desktop app can start,
but hot-spot/floating classification will fail until a trained
classifier exists. Options: ask the authors for the file, or train a
new Random Forest inside the desktop app's Training tab / notebooks.

### Running the ELTE desktop app (full install)

The pinned env targets Python 3.8 + GDAL + PyTorch — it cannot be
pip-installed into our Python 3.11 venv. It needs Conda:

``` cmd
:: install Miniconda/Anaconda first, then:
cd third_party\WasteDetection
conda env create -f desktop_app\environment.yml
conda activate WasteDetection-DesktopApp
python run_desktop_app.py
```

### Running the ELTE unit tests now (already set up)

A separate lightweight venv `venv-elte/` (numpy only) runs the two
pure-math test files without touching the Roboflow environment:

``` cmd
cd third_party\WasteDetection
..\..\venv-elte\Scripts\python.exe -m unittest unit_tests.index_calculator_test unit_tests.estimations_test
```

`gdal_utils_test` and `model_test` additionally need GDAL/PyTorch, i.e.
the full conda env above.

## Validation

A validation pass over the existing app (audit of `outputs/`, end-to-end
runs with real and invalid images, raw API response capture, and a common
result format for later Roboflow/ELTE comparison) lives in `validation/`:

- `validation/REPORT.md` — findings, test matrix, limitations
- `validation/result_format.md` — shared detection-result schema
- `validation/run_validation.py` — re-runnable harness
- `validation/results/`, `validation/screenshots/` — captured evidence

## Reference

- Roboflow model: https://universe.roboflow.com/object-detection-of-illegal-dumping-sites/aerial-dumping-sites
- Related (separate, multispectral/geospatial) research project:
  https://github.com/GISLab-ELTE/WasteDetection -- possible later
  reference; it is not the source of this Roboflow model.

## EcoScan web app (Django)

A full web interface (dashboard, analyze, map, history) built with Django,
using the EcoScan design system. It reuses `src/detector.py` unchanged:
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
