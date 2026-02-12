import csv

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from .models import AudioRecording
from django.shortcuts import render, redirect
from .forms import AudioUploadForm
import uuid
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from .models import Site, Participant, Visit, AudioRecording
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

def home(request):
    if request.user.is_authenticated:
        return redirect("/dashboard/")
    return redirect("/accounts/login/")


ALLOWED_ROLES = {"ADMIN", "DATA_MANAGER", "INVESTIGATOR", "AI_TEAM"}


@login_required
def export_audio_csv(request):
    role = getattr(request.user, "role", "")
    if role not in ALLOWED_ROLES and not request.user.is_superuser:
        return HttpResponse("Forbidden", status=403)

    qs = AudioRecording.objects.select_related("participant", "visit", "site").all().order_by("created_at")

    site_id = request.GET.get("site_id")
    qc_status = request.GET.get("qc_status")
    collector_id = request.GET.get("collector_id")

    if site_id:
        qs = qs.filter(site__site_id=site_id)
    if qc_status:
        qs = qs.filter(qc_status=qc_status)
    if collector_id:
        qs = qs.filter(visit__collector_id=collector_id)

    response = HttpResponse(content_type="text/csv")
    filename = f"kikohozi_audio_export_{timezone.now().date()}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "audio_id",
            "participant_id",
            "visit_id",
            "site_id",
            "recorded_datetime",
            "file_uri",
            "file_hash",
            "file_format",
            "sample_rate_hz",
            "duration_seconds",
            "device_id",
            "environment",
            "qc_status",
            "qc_reason",
            "created_at",
        ]
    )

    for a in qs:
        writer.writerow(
            [
                a.audio_id,
                a.participant.participant_id,
                a.visit.visit_id,
                a.site.site_id,
                a.recorded_datetime,
                a.file_uri,
                a.file_hash,
                a.file_format,
                a.sample_rate_hz,
                a.duration_seconds,
                a.device_id,
                a.environment,
                a.qc_status,
                a.qc_reason,
                a.created_at,
            ]
        )

    return response


@login_required
def dashboard_data(request):
    collector_id = request.GET.get("collector_id")

    qs = AudioRecording.objects.all()

    if collector_id:
        qs = qs.filter(visit__collector_id=collector_id)

    data = (
        qs.values("site__site_name")
        .annotate(total=Count("id"))
        .order_by("site__site_name")
    )
    return JsonResponse(list(data), safe=False)


@login_required
def dashboard(request):
    User = get_user_model()
    collectors = User.objects.order_by("username").all()

    total_recordings = AudioRecording.objects.count()
    pending_qc = AudioRecording.objects.filter(qc_status=AudioRecording.QCStatus.PENDING).count()
    pass_qc = AudioRecording.objects.filter(qc_status=AudioRecording.QCStatus.PASS).count()
    fail_qc = AudioRecording.objects.filter(qc_status=AudioRecording.QCStatus.FAIL).count()

    recent = (
        AudioRecording.objects
        .select_related("participant", "visit", "site")
        .order_by("-created_at")[:10]
    )

    context = {
        "collectors": collectors,
        "total_recordings": total_recordings,
        "pending_qc": pending_qc,
        "pass_qc": pass_qc,
        "fail_qc": fail_qc,
        "recent": recent,
    }
    return render(request, "dashboard.html", context)



@login_required
@require_POST
def upload_audio(request):
    uploaded_file = request.FILES.get("file")
    if not uploaded_file:
        return JsonResponse({"error": "file is required"}, status=400)

    participant_id = (request.POST.get("participant_id") or "").strip()
    visit_id = (request.POST.get("visit_id") or "").strip()
    site_id = (request.POST.get("site_id") or "").strip()

    if not participant_id or not visit_id or not site_id:
        return JsonResponse({"error": "participant_id, visit_id, site_id are required"}, status=400)

    device_id = (request.POST.get("device_id") or "").strip()
    environment = (request.POST.get("environment") or "").strip()
    audio_id = (request.POST.get("audio_id") or "").strip() or uuid.uuid4().hex

    # Auto create Site, Participant, Visit if missing
    site, _ = Site.objects.get_or_create(
        site_id=site_id,
        defaults={"site_name": site_id},
    )

    participant, created_participant = Participant.objects.get_or_create(
        participant_id=participant_id,
        defaults={"site": site},
    )

    if not created_participant:
        # if participant exists but has no site saved, attach it
        if hasattr(participant, "site") and participant.site_id is None:
            participant.site = site
            participant.save(update_fields=["site"])

    visit, created = Visit.objects.get_or_create(
        visit_id=visit_id,
        defaults={},
    )

    # If Visit has collector_id field, set it to current username
    if created and hasattr(visit, "collector_id"):
        visit.collector_id = request.user.username
        visit.save(update_fields=["collector_id"])

    a = AudioRecording.objects.create(
        audio_id=audio_id,
        participant=participant,
        visit=visit,
        site=site,
        file=uploaded_file,
        device_id=device_id,
        environment=environment,
    )

    return JsonResponse(
        {
            "ok": True,
            "audio_id": a.audio_id,
            "file_uri": a.file_uri,
            "qc_status": a.qc_status,
        }
    )

@login_required
def upload_page(request):
    return render(request, "upload_audio.html")

@login_required
def record_page(request):
    return render(request, "record.html")

@login_required
def recordings_list(request):
    qs = (
        AudioRecording.objects
        .select_related("participant", "visit", "site")
        .all()
        .order_by("-created_at")[:200]
    )
    return render(request, "recordings_list.html", {"recordings": qs})

from django.views.decorators.http import require_http_methods
from django.contrib import messages

@login_required
def qc_page(request):
    # show newest first
    qs = AudioRecording.objects.select_related("site", "participant", "visit").order_by("-created_at")
    return render(request, "qc_list.html", {"recordings": qs})


@login_required
@require_http_methods(["POST"])
def qc_update(request, pk):
    # pk is AudioRecording id (the database id)
    rec = get_object_or_404(AudioRecording, pk=pk)

    qc_status = request.POST.get("qc_status", "").strip()
    qc_reason = request.POST.get("qc_reason", "").strip()

    # allow only known values
    allowed = {AudioRecording.QCStatus.PENDING, AudioRecording.QCStatus.PASS, AudioRecording.QCStatus.FAIL}
    if qc_status not in allowed:
        return JsonResponse({"error": "Invalid qc_status"}, status=400)

    rec.qc_status = qc_status
    rec.qc_reason = qc_reason
    rec.save(update_fields=["qc_status", "qc_reason"])

    return redirect("qc-page")
