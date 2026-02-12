from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from django.forms.models import model_to_dict
from django.db import models

from .audit_context import get_actor
from .models import Site, Participant, Visit, AudioRecording, AuditLog

TRACKED = (Site, Participant, Visit, AudioRecording)

def safe_dict(instance):
    data = model_to_dict(instance)

    for k, v in list(data.items()):
        if isinstance(v, models.Model):
            data[k] = getattr(v, "pk", None)

        if hasattr(v, "isoformat"):
            data[k] = v.isoformat()

    if hasattr(instance, "file") and instance.file:
        data["file"] = instance.file.name

    return data

@receiver(pre_save)
def capture_old(sender, instance, **kwargs):
    if sender in TRACKED and instance.pk:
        try:
            old = sender.objects.get(pk=instance.pk)
            instance._old_snapshot = safe_dict(old)
        except sender.DoesNotExist:
            instance._old_snapshot = None

@receiver(post_save)
def log_save(sender, instance, created, **kwargs):
    if sender in TRACKED:
        AuditLog.objects.create(
            table_name=sender.__name__,
            record_pk=str(instance.pk),
            action="insert" if created else "update",
            old_value=getattr(instance, "_old_snapshot", None),
            new_value=safe_dict(instance),
            actor=get_actor(),
        )

@receiver(post_delete)
def log_delete(sender, instance, **kwargs):
    if sender in TRACKED:
        AuditLog.objects.create(
            table_name=sender.__name__,
            record_pk=str(instance.pk),
            action="delete",
            old_value=safe_dict(instance),
            new_value=None,
            actor=get_actor(),
        )
