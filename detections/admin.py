from django.contrib import admin

from .models import Analysis, Detection


class DetectionInline(admin.TabularInline):
    model = Detection
    extra = 0
    readonly_fields = ("class_name", "confidence", "x_center", "y_center", "width", "height")


@admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = ("original_name", "detection_count", "max_confidence", "status", "latitude", "longitude", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("original_name", "location_name", "notes")
    list_editable = ("status",)
    readonly_fields = ("raw_result", "created_at", "updated_at")
    inlines = [DetectionInline]


@admin.register(Detection)
class DetectionAdmin(admin.ModelAdmin):
    list_display = ("analysis", "class_name", "confidence")
    list_filter = ("class_name",)
