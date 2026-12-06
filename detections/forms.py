from django import forms
from django.conf import settings

from .models import Analysis

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else [data]
        files = [f for f in files if f]
        if not files:
            raise forms.ValidationError("Please choose at least one image.")
        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        for f in files:
            name = f.name.lower()
            if not any(name.endswith(ext) for ext in ALLOWED_EXT):
                raise forms.ValidationError(
                    f"Unsupported file: {f.name}. Use JPG, PNG, WEBP, BMP or TIFF."
                )
            if f.size > max_bytes:
                raise forms.ValidationError(
                    f"{f.name} is larger than {settings.MAX_UPLOAD_MB} MB."
                )
        return files


class AnalyzeForm(forms.Form):
    images = MultipleImageField()
    threshold = forms.IntegerField(min_value=0, max_value=100, initial=40)
    latitude = forms.FloatField(required=False, min_value=-90, max_value=90)
    longitude = forms.FloatField(required=False, min_value=-180, max_value=180)
    location_name = forms.CharField(required=False, max_length=160)
    notes = forms.CharField(required=False, widget=forms.Textarea)

    def clean(self):
        data = super().clean()
        lat, lon = data.get("latitude"), data.get("longitude")
        if (lat is None) != (lon is None):
            raise forms.ValidationError("Enter both latitude and longitude, or leave both empty.")
        return data


class SiteUpdateForm(forms.ModelForm):
    class Meta:
        model = Analysis
        fields = ["status", "location_name", "latitude", "longitude", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        data = super().clean()
        lat, lon = data.get("latitude"), data.get("longitude")
        if (lat is None) != (lon is None):
            raise forms.ValidationError("Enter both latitude and longitude, or leave both empty.")
        return data
