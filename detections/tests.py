import io
import shutil
import tempfile
from unittest import mock

import numpy as np
import cv2
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from src.detector import DetectionError

from .models import Analysis

TMP_MEDIA = tempfile.mkdtemp()


def make_jpeg(w=200, h=100):
    img = np.full((h, w, 3), 120, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    return SimpleUploadedFile("aerial.jpg", buf.tobytes(), content_type="image/jpeg")


FAKE_RESULT = {
    "predictions": [
        {"x": 50, "y": 50, "width": 40, "height": 30, "confidence": 0.92, "class": "dumping-sites"},
        {"x": 150, "y": 50, "width": 20, "height": 20, "confidence": 0.30, "class": "dumping-sites"},
        {"x": "bad", "y": 1, "width": 1, "height": 1, "confidence": 0.99},
    ]
}


@override_settings(MEDIA_ROOT=TMP_MEDIA)
@mock.patch("config.ROBOFLOW_API_KEY", "test-key")
@mock.patch("config.ROBOFLOW_MODEL_ID", "aerial-dumping-sites/3")
class AnalyzeFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def test_pages_render_empty(self):
        for name in ["landing", "dashboard", "analyze", "map", "history"]:
            r = self.client.get(reverse(f"detections:{name}"))
            self.assertEqual(r.status_code, 200, name)

    @mock.patch("src.detector._run_inference", return_value=FAKE_RESULT)
    def test_upload_runs_detection_and_filters_threshold(self, infer):
        r = self.client.post(
            reverse("detections:analyze"),
            {"images": make_jpeg(), "threshold": 40, "latitude": "34.02", "longitude": "-6.83", "location_name": "Rabat"},
        )
        a = Analysis.objects.get()
        self.assertRedirects(r, a.get_absolute_url())
        infer.assert_called_once()
        self.assertEqual(a.detection_count, 1)  # 0.30 below threshold, malformed skipped
        self.assertAlmostEqual(a.max_confidence, 0.92)
        self.assertEqual((a.image_width, a.image_height), (200, 100))
        self.assertTrue(a.annotated_image.name)
        self.assertEqual(a.latitude, 34.02)

        for url in [a.get_absolute_url(), reverse("detections:dashboard"), reverse("detections:map"),
                    reverse("detections:history"), reverse("detections:export_csv")]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

        data = self.client.get(reverse("detections:export_json", args=[a.pk])).json()
        self.assertEqual(len(data["detections"]), 1)
        self.assertEqual(data["detections"][0]["bbox"]["x1"], 30)

    @mock.patch("src.detector._run_inference", return_value={"predictions": []})
    def test_no_detection_is_dismissed(self, _):
        self.client.post(reverse("detections:analyze"), {"images": make_jpeg(), "threshold": 40})
        self.assertEqual(Analysis.objects.get().status, Analysis.Status.DISMISSED)

    @mock.patch("src.detector._run_inference", side_effect=DetectionError(
        "Roboflow inference failed. Check your internet connection -- this is a cloud API."))
    def test_offline_shows_banner_and_saves_nothing(self, _):
        r = self.client.post(reverse("detections:analyze"), {"images": make_jpeg(), "threshold": 40})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Inference API is unreachable")
        self.assertEqual(Analysis.objects.count(), 0)

    def test_corrupt_image(self):
        bad = SimpleUploadedFile("broken.jpg", b"not an image", content_type="image/jpeg")
        r = self.client.post(reverse("detections:analyze"), {"images": bad, "threshold": 40})
        self.assertContains(r, "Unsupported or corrupted file")
        self.assertEqual(Analysis.objects.count(), 0)

    def test_wrong_extension_rejected(self):
        f = SimpleUploadedFile("notes.txt", b"hello")
        r = self.client.post(reverse("detections:analyze"), {"images": f, "threshold": 40})
        self.assertContains(r, "Unsupported file")

    @mock.patch("src.detector._run_inference", return_value=FAKE_RESULT)
    def test_status_update_and_delete(self, _):
        self.client.post(reverse("detections:analyze"), {"images": make_jpeg(), "threshold": 40})
        a = Analysis.objects.get()
        r = self.client.post(a.get_absolute_url(), {"status": "cleaned", "location_name": "Salé", "latitude": "", "longitude": "", "notes": "done"})
        self.assertRedirects(r, a.get_absolute_url())
        a.refresh_from_db()
        self.assertEqual(a.status, "cleaned")
        self.client.post(reverse("detections:delete", args=[a.pk]))
        self.assertEqual(Analysis.objects.count(), 0)


class ConfigMissingTests(TestCase):
    @mock.patch("config.ROBOFLOW_API_KEY", "")
    def test_missing_key_shows_config_banner(self):
        r = self.client.post(reverse("detections:analyze"), {"images": make_jpeg(), "threshold": 40})
        self.assertContains(r, "Model not configured")
