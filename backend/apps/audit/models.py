from django.conf import settings
from django.db import models
from backend.api.models import ImmutableRecord

class AuditEvent(ImmutableRecord):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, null=True)
    action = models.CharField(max_length=100)
    object_type = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100)
    detail = models.JSONField(default=dict)
