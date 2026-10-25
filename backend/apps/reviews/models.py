from django.conf import settings
from django.db import models
from backend.api.models import ImmutableRecord

class ReviewDecision(ImmutableRecord):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='reviews')
    indicator_id = models.CharField(max_length=100, blank=True)
    comment = models.TextField(blank=True)
    decision = models.CharField(max_length=30, default='comment', choices=[(r,r) for r in ('comment','changes_requested','approved')])
    snapshot = models.ForeignKey('studies.StudySnapshot', on_delete=models.PROTECT, null=True, blank=True)
    study_revision = models.PositiveIntegerField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
