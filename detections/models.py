from django.db import models
from django.urls import reverse


class Analysis(models.Model):
    """One uploaded aerial image and the result of running the detector on it."""

    class Status(models.TextChoices):
        REPORTED = "reported", "Reported"
        VERIFIED = "verified", "Verified"
        CLEANING = "cleaning", "Cleaning in progress"
        CLEANED = "cleaned", "Cleaned"
        DISMISSED = "dismissed", "Dismissed"

    original_name = models.CharField(max_length=255)
    image = models.ImageField(upload_to="uploads/%Y/%m/")
    annotated_image = models.ImageField(upload_to="annotated/%Y/%m/", blank=True)
    image_width = models.PositiveIntegerField(null=True, blank=True)
    image_height = models.PositiveIntegerField(null=True, blank=True)

    model_id = models.CharField(max_length=120, blank=True)
    engine = models.CharField(max_length=60, default="roboflow-hosted")
    threshold = models.FloatField(default=0.4, help_text="Confidence threshold (0-1)")
    detection_count = models.PositiveIntegerField(default=0)
    max_confidence = models.FloatField(null=True, blank=True)
    avg_confidence = models.FloatField(null=True, blank=True)
    raw_result = models.JSONField(default=dict, blank=True)

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    location_name = models.CharField(max_length=160, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.REPORTED
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "analyses"

    def __str__(self):
        return f"{self.original_name} ({self.detection_count} detections)"

    def get_absolute_url(self):
        return reverse("detections:detail", args=[self.pk])

    @property
    def has_location(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def is_site(self):
        """An analysis with at least one detection is a dumping 'Site'."""
        return self.detection_count > 0

    @property
    def severity(self):
        """Simple severity bucket used for colours on the map and badges."""
        if not self.detection_count:
            return "none"
        if (self.max_confidence or 0) >= 0.85 or self.detection_count >= 3:
            return "high"
        if (self.max_confidence or 0) >= 0.6:
            return "medium"
        return "low"

    def to_result_dict(self):
        """Export using the shared format from validation/result_format.md."""
        return {
            "id": self.pk,
            "image_filename": self.original_name,
            "engine": self.engine,
            "model_id": self.model_id,
            "timestamp": self.created_at.isoformat(),
            "threshold": self.threshold,
            "status": self.status,
            "location": (
                {"latitude": self.latitude, "longitude": self.longitude, "name": self.location_name}
                if self.has_location
                else None
            ),
            "image": {"width": self.image_width, "height": self.image_height},
            "detections": [d.to_dict() for d in self.detections.all()],
        }


class Detection(models.Model):
    """One bounding box returned by the model."""

    analysis = models.ForeignKey(
        Analysis, on_delete=models.CASCADE, related_name="detections"
    )
    class_name = models.CharField(max_length=120)
    confidence = models.FloatField()
    x_center = models.FloatField()
    y_center = models.FloatField()
    width = models.FloatField()
    height = models.FloatField()

    class Meta:
        ordering = ["-confidence"]

    def __str__(self):
        return f"{self.class_name} {self.confidence:.0%}"

    @property
    def x1(self):
        return int(self.x_center - self.width / 2)

    @property
    def y1(self):
        return int(self.y_center - self.height / 2)

    @property
    def x2(self):
        return int(self.x_center + self.width / 2)

    @property
    def y2(self):
        return int(self.y_center + self.height / 2)

    @property
    def confidence_pct(self):
        return round(self.confidence * 100, 1)

    def box_percent(self):
        """Box position as % of image size, for HTML overlays."""
        a = self.analysis
        if not a.image_width or not a.image_height:
            return None
        left = max(0.0, self.x1 / a.image_width * 100)
        top = max(0.0, self.y1 / a.image_height * 100)
        return {
            "left": round(left, 2),
            "top": round(top, 2),
            "width": round(min(100 - left, self.width / a.image_width * 100), 2),
            "height": round(min(100 - top, self.height / a.image_height * 100), 2),
        }

    def to_dict(self):
        return {
            "class": self.class_name,
            "confidence": self.confidence,
            "bbox": {
                "x_center": self.x_center,
                "y_center": self.y_center,
                "width": self.width,
                "height": self.height,
                "x1": self.x1,
                "y1": self.y1,
                "x2": self.x2,
                "y2": self.y2,
            },
        }
