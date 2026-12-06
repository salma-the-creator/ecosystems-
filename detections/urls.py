from django.urls import path

from . import views

app_name = "detections"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("analyze/", views.analyze, name="analyze"),
    path("map/", views.map_view, name="map"),
    path("history/", views.history, name="history"),
    path("history/export.csv", views.export_csv, name="export_csv"),
    path("analysis/<int:pk>/", views.detail, name="detail"),
    path("analysis/<int:pk>/delete/", views.delete, name="delete"),
    path("analysis/<int:pk>/export.json", views.export_json, name="export_json"),
]
