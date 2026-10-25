from django.db import models
from backend.api.models import Record, ImmutableRecord
from django.conf import settings

class StudySection(Record):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='sections')
    key = models.CharField(max_length=100)
    title = models.CharField(max_length=300)
    content = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    revision = models.PositiveIntegerField(default=1)
    class Meta:
        ordering = ['order','created_at']
        constraints = [models.UniqueConstraint(fields=['study','key'], name='study_section_key')]

class SectionRevision(ImmutableRecord):
    section = models.ForeignKey(StudySection, on_delete=models.PROTECT, related_name='history')
    number = models.PositiveIntegerField()
    payload = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['section','number'], name='section_revision_number')]
