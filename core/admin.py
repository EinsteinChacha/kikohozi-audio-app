from django.contrib import admin
from .models import Site, Participant, Visit, AudioRecording, AuditLog

admin.site.register(Site)
admin.site.register(Participant)
admin.site.register(Visit)
admin.site.register(AudioRecording)

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "table_name", "action", "record_pk", "actor")
    list_filter = ("table_name", "action", "created_at")
    search_fields = ("record_pk", "actor__username")
    readonly_fields = ("table_name", "record_pk", "action", "old_value", "new_value", "actor", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
