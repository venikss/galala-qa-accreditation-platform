from backend.apps.records.models import WorkspaceRecord
import uuid
from django.conf import settings
from django.db import models
from backend.api.models import Record

def private_evidence_path(instance, filename):
    return f'evidence/{instance.evidence.study_id or instance.evidence.workspace_id}/{instance.evidence_id}/{uuid.uuid4().hex}'

class Evidence(WorkspaceRecord):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='evidence', null=True, blank=True)
    title = models.CharField(max_length=300)
    code = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    issuer = models.CharField(max_length=300, blank=True)
    coverage_period = models.CharField(max_length=200, blank=True)
    confidentiality = models.CharField(max_length=20, default='internal', choices=[('public','public'),('internal','internal'),('restricted','restricted')])
    valid_from = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    current_version = models.ForeignKey('EvidenceVersion', on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['workspace', 'code'],name='evidence_workspace_identity'), models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False)), name='evidence_one_owner'), models.UniqueConstraint(fields=['study','code','source_scope_key'], name='study_evidence_source_scope')]

class EvidenceVersion(Record):
    evidence = models.ForeignKey(Evidence, on_delete=models.PROTECT, related_name='versions')
    number = models.PositiveIntegerField()
    file = models.FileField(upload_to=private_evidence_path)
    original_name = models.CharField(max_length=300)
    sha256 = models.CharField(max_length=64)
    size = models.PositiveBigIntegerField()
    scan_status = models.CharField(max_length=20, default='pending', choices=[(r,r) for r in ('pending','accepted','rejected','error')])
    scan_detail = models.CharField(max_length=500, blank=True)
    scan_attempts = models.PositiveIntegerField(default=0)
    next_scan_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['evidence','number'], name='evidence_version_number')]
    def save(self, *args, **kwargs):
        if not self._state.adding:
            original = type(self).objects.get(pk=self.pk)
            if any(getattr(original, field) != getattr(self, field) for field in ('evidence_id','number','original_name','sha256','size','file')):
                raise ValueError('Evidence content and provenance are immutable')
        return super().save(*args, **kwargs)

class EvidenceLink(Record):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='evidence_links')
    indicator_id = models.CharField(max_length=100)
    requirement_id = models.CharField(max_length=120)
    evidence_version = models.ForeignKey(EvidenceVersion, on_delete=models.PROTECT, related_name='links')
    class Meta:
        constraints = [models.UniqueConstraint(fields=['study','indicator_id','requirement_id','evidence_version'], name='unique_requirement_evidence')]
