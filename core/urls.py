from django.urls import path
from .views import home,export_audio_csv, dashboard_data, dashboard, upload_audio, upload_page,record_page, recordings_list
from .views import qc_page, qc_update

urlpatterns = [
    path("", home, name="home"),
    path("export/audio.csv", export_audio_csv, name="export_audio_csv"),
    path("dashboard-data/", dashboard_data, name="dashboard_data"),
    path("dashboard/", dashboard, name="dashboard"),
    path("upload-audio/", upload_audio, name="upload_audio"),
    path("upload/", upload_page, name="upload_page"),
    path("record/", record_page, name="record_page"),
    path("recordings/", recordings_list, name="recordings_list"),
    path("qc/", qc_page, name="qc_page"),
    path("qc/update/<int:pk>/", qc_update, name="qc_update"),

]
