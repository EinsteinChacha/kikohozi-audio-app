import hashlib
import wave
from django.conf import settings
from django.core.files.storage import default_storage
from django.db import models
from django.utils import timezone


def audio_upload_path(instance, filename):
    return f"audio/{instance.site.site_id}/{instance.participant.participant_id}/{timezone.now().date()}/{filename}"


class Site(models.Model):
    site_id = models.CharField(max_length=50, unique=True)
    site_name = models.CharField(max_length=200)
    region = models.CharField(max_length=200, blank=True, default="")
    facility_name = models.CharField(max_length=200, blank=True, default="")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.site_name} ({self.site_id})"


class Participant(models.Model):
    participant_id = models.CharField(max_length=64, unique=True)  # research code only
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="participants")
    enrollment_date = models.DateField(default=timezone.now)
    sex = models.CharField(max_length=20, blank=True, default="")
    year_of_birth = models.IntegerField(null=True, blank=True)
    consent_version = models.CharField(max_length=50, blank=True, default="")
    consent_date = models.DateField(null=True, blank=True)
    withdrawn = models.BooleanField(default=False)
    withdrawal_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.participant_id


class Visit(models.Model):
    class VisitType(models.TextChoices):
        SCREENING = "SCREENING", "Screening"
        FOLLOW_UP = "FOLLOW_UP", "Follow up"

    visit_id = models.CharField(max_length=64, unique=True)
    participant = models.ForeignKey(Participant, on_delete=models.PROTECT, related_name="visits")
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="visits")
    visit_datetime = models.DateTimeField(default=timezone.now)
    visit_type = models.CharField(max_length=20, choices=VisitType.choices, default=VisitType.SCREENING)
    collector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="collected_visits",
    )
    notes = models.TextField(blank=True, default="")

    def __str__(self):
        return self.visit_id


class AudioRecording(models.Model):
    class QCStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PASS = "PASS", "Pass"
        FAIL = "FAIL", "Fail"

    audio_id = models.CharField(max_length=64, unique=True)
    participant = models.ForeignKey(Participant, on_delete=models.PROTECT, related_name="audio")
    visit = models.ForeignKey(Visit, on_delete=models.PROTECT, related_name="audio")
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="audio")

    recorded_datetime = models.DateTimeField(default=timezone.now)

    file = models.FileField(upload_to=audio_upload_path)
    file_uri = models.TextField(blank=True, default="")
    file_hash = models.CharField(max_length=64, blank=True, default="")
    file_format = models.CharField(max_length=16, blank=True, default="")
    sample_rate_hz = models.IntegerField(null=True, blank=True)
    duration_seconds = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)

    device_id = models.CharField(max_length=100, blank=True, default="")
    environment = models.CharField(max_length=100, blank=True, default="")

    qc_status = models.CharField(max_length=16, choices=QCStatus.choices, default=QCStatus.PENDING)
    qc_reason = models.CharField(max_length=300, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.file and (not self.file_hash or not self.file_uri):
            self.file_uri = self.file.url

            try:
                with default_storage.open(self.file.name, "rb") as f:
                    content = f.read()
                self.file_hash = hashlib.sha256(content).hexdigest()
            except Exception:
                self.qc_status = self.QCStatus.FAIL
                self.qc_reason = "Could not read file for hashing"

            name_lower = self.file.name.lower()
            if name_lower.endswith(".wav"):
                self.file_format = "wav"
                try:
                    with default_storage.open(self.file.name, "rb") as f:
                        with wave.open(f, "rb") as wf:
                            self.sample_rate_hz = wf.getframerate()
                            frames = wf.getnframes()
                            duration = frames / float(self.sample_rate_hz) if self.sample_rate_hz else None
                            if duration is not None:
                                self.duration_seconds = duration
                            self.qc_status = self.QCStatus.PASS
                except Exception:
                    self.qc_status = self.QCStatus.FAIL
                    self.qc_reason = "Could not parse wav metadata"
            else:
                self.file_format = "other"

            super().save(
                update_fields=[
                    "file_uri",
                    "file_hash",
                    "file_format",
                    "sample_rate_hz",
                    "duration_seconds",
                    "qc_status",
                    "qc_reason",
                ]
            )


class AuditLog(models.Model):
    table_name = models.CharField(max_length=100)
    record_pk = models.CharField(max_length=100)
    action = models.CharField(max_length=20)  # insert update delete
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.table_name} {self.action} {self.record_pk}"

    class Meta:
        ordering = ["-created_at"]

