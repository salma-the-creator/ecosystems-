import csv
import json
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AnalyzeForm, SiteUpdateForm
from .models import Analysis
from .services import AnalysisError, run_analysis


def landing(request):
    stats = Analysis.objects.aggregate(
        images=Count("id"),
        sites=Count("id", filter=Q(detection_count__gt=0)),
        cleaned=Count("id", filter=Q(status=Analysis.Status.CLEANED)),
        avg_conf=Avg("avg_confidence"),
    )
    return render(request, "detections/landing.html", {"stats": stats})


def dashboard(request):
    qs = Analysis.objects.all()
    sites = qs.filter(detection_count__gt=0)
    kpi = qs.aggregate(
        images=Count("id"),
        detections=Sum("detection_count"),
        avg_conf=Avg("avg_confidence"),
    )
    kpi["sites"] = sites.count()
    kpi["cleaned"] = sites.filter(status=Analysis.Status.CLEANED).count()

    since = timezone.now() - timedelta(days=29)
    per_day = {
        row["day"]: row
        for row in qs.filter(created_at__gte=since)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(images=Count("id"), detections=Sum("detection_count"))
    }
    today = timezone.localdate()
    timeline = []
    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        row = per_day.get(day, {})
        timeline.append(
            {
                "label": day.strftime("%b %d"),
                "images": row.get("images", 0),
                "detections": row.get("detections") or 0,
            }
        )

    by_status = {
        s.label: sites.filter(status=s.value).count() for s in Analysis.Status
    }
    by_location = list(
        sites.exclude(location_name="")
        .values("location_name")
        .annotate(n=Count("id"))
        .order_by("-n")[:6]
    )

    return render(
        request,
        "detections/dashboard.html",
        {
            "kpi": kpi,
            "timeline": timeline,
            "by_status": by_status,
            "by_location": by_location,
            "recent": qs[:8],
            "nav": "dashboard",
        },
    )


def analyze(request):
    error = None
    if request.method == "POST":
        form = AnalyzeForm(request.POST, request.FILES)
        if form.is_valid():
            data = form.cleaned_data
            done, failed = [], []
            for upload in data["images"]:
                try:
                    done.append(
                        run_analysis(
                            upload,
                            threshold=data["threshold"] / 100,
                            latitude=data.get("latitude"),
                            longitude=data.get("longitude"),
                            location_name=data.get("location_name", ""),
                            notes=data.get("notes", ""),
                        )
                    )
                except AnalysisError as exc:
                    failed.append((upload.name, exc))
                    if exc.kind in ("config", "offline"):
                        break  # No point trying the rest.

            if failed:
                name, exc = failed[0]
                error = {"kind": exc.kind, "file": name, "message": str(exc)}
            if done and not failed:
                if len(done) == 1:
                    messages.success(request, "Analysis complete and saved to history.")
                    return redirect(done[0])
                messages.success(request, f"{len(done)} images analyzed and saved to history.")
                return redirect("detections:history")
            if done:
                messages.success(request, f"{len(done)} image(s) analyzed; {len(failed)} failed.")
    else:
        form = AnalyzeForm()

    return render(
        request,
        "detections/analyze.html",
        {"form": form, "error": error, "recent": Analysis.objects.all()[:4], "nav": "analyze"},
    )


def detail(request, pk):
    analysis = get_object_or_404(Analysis, pk=pk)
    if request.method == "POST":
        form = SiteUpdateForm(request.POST, instance=analysis)
        if form.is_valid():
            form.save()
            messages.success(request, "Site updated.")
            return redirect(analysis)
    else:
        form = SiteUpdateForm(instance=analysis)
    return render(
        request,
        "detections/detail.html",
        {
            "a": analysis,
            "form": form,
            "detections": analysis.detections.all(),
            "nav": "history",
        },
    )


@require_POST
def delete(request, pk):
    analysis = get_object_or_404(Analysis, pk=pk)
    analysis.image.delete(save=False)
    analysis.annotated_image.delete(save=False)
    analysis.delete()
    messages.success(request, "Analysis deleted.")
    return redirect("detections:history")


def history(request):
    qs = Analysis.objects.all()
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    only = request.GET.get("only", "")
    if q:
        qs = qs.filter(Q(original_name__icontains=q) | Q(location_name__icontains=q) | Q(notes__icontains=q))
    if status in Analysis.Status.values:
        qs = qs.filter(status=status)
    if only == "sites":
        qs = qs.filter(detection_count__gt=0)
    elif only == "clean":
        qs = qs.filter(detection_count=0)
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "detections/history.html",
        {
            "page": page,
            "q": q,
            "status": status,
            "only": only,
            "statuses": Analysis.Status.choices,
            "nav": "history",
        },
    )


def map_view(request):
    sites = Analysis.objects.filter(latitude__isnull=False, longitude__isnull=False)
    status = request.GET.get("status", "")
    if status in Analysis.Status.values:
        sites = sites.filter(status=status)
    markers = [
        {
            "id": a.pk,
            "lat": a.latitude,
            "lng": a.longitude,
            "name": a.location_name or a.original_name,
            "count": a.detection_count,
            "conf": round((a.max_confidence or 0) * 100, 1),
            "status": a.get_status_display(),
            "severity": a.severity,
            "url": a.get_absolute_url(),
            "date": a.created_at.strftime("%b %d, %Y"),
        }
        for a in sites
    ]
    return render(
        request,
        "detections/map.html",
        {
            "sites": sites,
            "markers_json": json.dumps(markers),
            "status": status,
            "statuses": Analysis.Status.choices,
            "missing_location": Analysis.objects.filter(latitude__isnull=True).count(),
            "nav": "map",
        },
    )


def export_json(request, pk):
    analysis = get_object_or_404(Analysis, pk=pk)
    resp = JsonResponse(analysis.to_result_dict(), json_dumps_params={"indent": 2})
    resp["Content-Disposition"] = f'attachment; filename="dumpsight_{analysis.pk}.json"'
    return resp


def export_csv(request):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="dumpsight_sites.csv"'
    w = csv.writer(resp)
    w.writerow(["id", "image", "date", "status", "detections", "max_confidence", "latitude", "longitude", "location", "notes"])
    for a in Analysis.objects.all():
        w.writerow([
            a.pk, a.original_name, a.created_at.isoformat(), a.status, a.detection_count,
            f"{a.max_confidence:.4f}" if a.max_confidence is not None else "",
            a.latitude if a.latitude is not None else "", a.longitude if a.longitude is not None else "",
            a.location_name, a.notes,
        ])
    return resp
