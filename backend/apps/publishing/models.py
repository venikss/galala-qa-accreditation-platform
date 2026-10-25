from __future__ import annotations

import uuid
from django.conf import settings
from django.db import models


class ExportJob(models.Model):
    """Durable job/outbox record; a broker outage must not discard user requests."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    study = models.ForeignKey("studies.Study", on_delete=models.PROTECT, related_name="exports", null=True, blank=True)
    snapshot = models.ForeignKey("studies.StudySnapshot", on_delete=models.PROTECT, related_name="exports",null=True,blank=True)
    workspace = models.ForeignKey("records.RecordWorkspace",on_delete=models.PROTECT,null=True,blank=True)
    record_snapshot = models.ForeignKey("records.RecordSnapshot",on_delete=models.PROTECT,null=True,blank=True)
    @property
    def frozen_snapshot(self): return self.snapshot if self.snapshot_id else self.record_snapshot
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    scope = models.CharField(max_length=16, default="study")
    selection_id = models.CharField(max_length=100, blank=True)
    course_id = models.UUIDField(null=True, blank=True)
    dataset_id = models.UUIDField(null=True,blank=True)
    kind = models.CharField(max_length=40, default="self-study")
    format = models.CharField(max_length=8, default="zip")
    approved_only = models.BooleanField(default=False)
    status = models.CharField(max_length=16, default="queued", db_index=True)
    progress = models.PositiveSmallIntegerField(default=0)
    error_code = models.CharField(max_length=80, blank=True)
    error_message = models.TextField(blank=True)
    artifact = models.FileField(upload_to="exports/%Y/%m/", blank=True)
    artifact_sha256 = models.CharField(max_length=64, blank=True)
    artifact_size = models.PositiveBigIntegerField(default=0)
    filename = models.CharField(max_length=255, blank=True)
    manifest = models.JSONField(default=dict)
    attempts = models.PositiveSmallIntegerField(default=0)
    lease_token = models.UUIDField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True,snapshot__isnull=False,record_snapshot__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False,snapshot__isnull=True,record_snapshot__isnull=False)),name='export_one_snapshot_scope')]
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "dispatched_at"], name="publishing_dispatch_idx")]


class RestoreRecord(models.Model):
    """Preserve original review/identity provenance without granting imported trust."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    study = models.ForeignKey("studies.Study", on_delete=models.PROTECT, related_name="restores")
    source_manifest = models.JSONField()
    source_payload = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("Restore provenance is immutable.")
        return super().save(*args, **kwargs)

class GeneratedEvidence(models.Model):
    """Idempotent generated-artifact registration with frozen source provenance."""
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    job=models.OneToOneField(ExportJob,on_delete=models.PROTECT,related_name='evidence_registration')
    evidence=models.ForeignKey('evidence.Evidence',on_delete=models.PROTECT)
    source=models.JSONField()
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
    def save(self,*args,**kwargs):
        if not self._state.adding:raise ValueError('Generated evidence provenance is immutable.')
        return super().save(*args,**kwargs)
