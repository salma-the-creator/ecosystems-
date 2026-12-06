# Validation Report — Waste Detection (Roboflow phase)

Date: 2026-11-21
Engine under test: `roboflow-hosted` — model `aerial-dumping-sites/3`
via `https://serverless.roboflow.com` (cloud inference)
Method: `inference-sdk` `InferenceHTTPClient.infer()` → OpenCV annotation
Scope: validation only — no implementation was modified.

## 1. Audit of existing `outputs/`

`images/` is empty — all prior results came through the Gradio UI
(temp-file uploads), which explains the non-`test.jpg` filenames.

| File | Size | Verified contents |
| --- | --- | --- |
| `511_detected.jpg` | 4800x2751 | Aerial landfill scene with **1 red box** labelled `dumping-sites 100%` — genuine annotated output |
| `4d5ebd9a49e2ae6904020000_detected.webp` | 590x443 | Aerial landfill scene, **no boxes** — genuine zero-detection output |
| `thumb_detected.jpg` | 200x119 | Small aerial image, **no boxes** — genuine zero-detection output |

All three carry the `_detected` postfix produced by `src/detector.py`,
use the red-box/`CLASS %` label style drawn by that code, and are real
aerial images — consistent with genuine app output, not fabricated.

**Audit findings / inconsistencies**

- Source images for these outputs are not preserved (Gradio temp files),
  so original vs annotated comparison is only possible for `511_detected.jpg`
  where the drawn box survives in the file itself.
- Re-running `511_detected.jpg` produced output `511_detected_detected.jpg`
  (double postfix) — cosmetic naming issue when outputs are re-used as inputs.

## 2. End-to-end test results

Raw API responses saved to `validation/results/*.json`
(`validation/run_validation.py`).

| # | Input | Predictions | Boxes drawn | Status |
| --- | --- | --- | --- | --- |
| 1 | `outputs/511_detected.jpg` (real aerial, 4800x2751) | 2 | 2 | ok |
| 2 | `outputs/4d5ebd9a49e2ae6904020000_detected.webp` (real aerial, 590x443) | 0 | 0 | ok |
| 3 | `outputs/thumb_detected.jpg` (real aerial, 200x119) | 0 | 0 | ok |
| 4 | `validation/not_an_image.jpg` (text file, fake ext) | — | — | error (expected) |
| 5 | `nonexistent.jpg` | — | — | error (expected) |

### Test 1 — detection detail (the only positive result)

| Class | Confidence | Center (x, y) | Size (w x h) | Corners (x1,y1,x2,y2) |
| --- | --- | --- | --- | --- |
| dumping-sites | 0.9999988 | (2471.0, 745.0) | 414 x 646 | (2264, 422, 2678, 1068) |
| dumping-sites | 0.9999986 | (2867.5, 847.0) | 477 x 444 | (2629, 625, 3106, 1069) |

Verification: both boxes appear in
`validation/screenshots/annotated_two_detections.jpg` at exactly the
coordinates above — box 2 overlays the box drawn in the earlier UI run,
confirming the center→corner conversion and clipping are correct.
Caveat: the input already contained the previously drawn red box, which
likely contributed to the second detection on re-run.

### Confidence distribution

Only class present: `dumping-sites`. Detected confidences:
0.9999988, 0.9999986 — both effectively 100%. No mid/low-confidence
detections observed in this image set.

### CLI error paths (user-facing)

- `python main.py nonexistent.jpg` → `Error: Image not found: nonexistent.jpg`, exit 1
- `python main.py validation/not_an_image.jpg` → `Error: OpenCV could not read ...`, exit 1
- `python main.py` (no args) → usage text, exit 1

### UI code path (Gradio handler, same function the button calls)

- Valid image → returns annotated output path + `0 detection(s). Saved to: ...`
- No image → `Please upload an image first.`
- Server confirmed live at http://127.0.0.1:7860 (HTTP 200)

### Negative/error-case detail

The validation harness calls the raw API first, so invalid files surface
as `api_error` (`HTTP 400 Bad Request` from Roboflow). Through the app's
own entry points (`main.py`, `app.py`) the friendlier `DetectionError`
messages above are produced — both layers behave correctly.

## 3. Evidence

- `validation/screenshots/annotated_two_detections.jpg` — 2 boxes + labels
- `validation/screenshots/annotated_zero_detections.webp` — zero-detection output
- `validation/results/*.json` — raw API responses + common-format records
- `validation/result_format.md` — common result schema

## 4. Known limitations

- `images/` empty — no curated local test set; inputs only exist via UI uploads.
- Single class (`dumping-sites`) — no class diversity to test.
- Only one image produced detections; no low/medium-confidence results observed.
- Zero-detection outputs are visually indistinguishable from inputs
  (no "no detections" marker drawn).
- Double `_detected` postfix when an output is re-run as input.
- Cloud dependency: inference fails without internet/API access (by design).
- ELTE component remains unintegrated and lacks its pretrained model file
  (upstream Git LFS budget exhausted).

## 5. Suggested improvements before next phase

1. Curate a small labelled test set in `images/` (several aerial images,
   incl. a known negative) so regression runs are repeatable.
2. Persist structured results alongside annotated images (the JSON record
   in `result_format.md`) — enables comparison once ELTE results exist.
3. Draw a visible marker/text on zero-detection outputs so "ran and found
   nothing" is distinguishable from "didn't run".
4. De-duplicate output naming (`name_detected_detected.jpg`).
5. For ELTE evaluation: obtain `random_forest_model.sav` from the authors
   or retrain, and acquire a 4-band (BGR+NIR) GeoTIFF sample — its inputs
   are multispectral, so the current RGB test images cannot exercise it.
6. Add a confidence threshold display/filter if lower-confidence
   detections become relevant.
