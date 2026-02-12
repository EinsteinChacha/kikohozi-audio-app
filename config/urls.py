from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core.views import export_audio_csv

urlpatterns = [
    path("admin/", admin.site.urls),
    path("export/audio/", export_audio_csv),
    path("accounts/", include("accounts.urls")),  # add this line
    path("", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)