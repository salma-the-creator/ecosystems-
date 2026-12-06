# Common Detection Result Format

A shared result structure so Roboflow (and later ELTE) detections can be
compared and stored consistently. This is a documentation contract —
it does not change the existing implementations.

## Schema

``` json
{
  "image_filename": "511_detected.jpg",
  "engine": "roboflow-hosted",
  "model_id": "aerial-dumping-sites/3",
  "timestamp": "2026-11-21T13:58:12+00:00",
  "image": { "width": 4800, "height": 2751 },
  "detections": [
    {
      "class": "dumping-sites",
      "confidence": 0.9999988079071045,
      "bbox": {
        "x_center": 2471.0,
        "y_center": 745.0,
        "width": 414.0,
        "height": 646.0,
        "x1": 2264,
        "y1": 422,
        "x2": 2678,
        "y2": 1068
      }
    }
  ]
}
```

## Field definitions

| Field | Type | Description |
| --- | --- | --- |
| `image_filename` | string | Name of the input image file |
| `engine` | string | Detection engine, e.g. `roboflow-hosted`, `elte-rf`, `elte-unet` |
| `model_id` | string | Model identifier (`project/version` for Roboflow) |
| `timestamp` | string | ISO 8601 UTC timestamp of when detection ran |
| `image.width` / `image.height` | int | Input image size in pixels |
| `detections[].class` | string | Predicted class label |
| `detections[].confidence` | float | Confidence score in [0, 1] |
| `detections[].bbox.x_center` / `y_center` / `width` / `height` | float | Roboflow native center-based box |
| `detections[].bbox.x1` / `y1` / `x2` / `y2` | int | Derived corner coordinates (what gets drawn) |

## Notes

- Roboflow returns **center-based** boxes (`x`, `y`, `width`, `height`).
  Corner coordinates are derived by `x1 = cx - w/2` etc., clipped to the
  image bounds before drawing.
- `detections` is an empty list when nothing is found — a valid result,
  not an error.
- `validation/results/*.json` files produced by `run_validation.py`
  contain this structure plus the untouched `raw_response` from the API
  and `status` (`ok` / `detector_error` / `api_error`).
- Errors are represented as `status` + `error` fields instead of a
  `detections` list, so failure cases can be recorded in the same store.
