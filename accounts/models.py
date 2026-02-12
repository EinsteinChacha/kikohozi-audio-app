from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        DATA_MANAGER = "DATA_MANAGER", "Data Manager"
        RESEARCH_ASSISTANT = "RESEARCH_ASSISTANT", "Research Assistant"
        INVESTIGATOR = "INVESTIGATOR", "Investigator"
        AI_TEAM = "AI_TEAM", "AI Team"

    role = models.CharField(
        max_length=32,
        choices=Role.choices,
        default=Role.RESEARCH_ASSISTANT
    )
