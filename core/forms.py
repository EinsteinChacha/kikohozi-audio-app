from django import forms
from .models import AudioRecording

class AudioUploadForm(forms.ModelForm):
    class Meta:
        model = AudioRecording
        fields = [
            "audio_id",
            "participant",
            "visit",
            "site",
            "recorded_datetime",
            "file",
            "device_id",
            "environment",
        ]
