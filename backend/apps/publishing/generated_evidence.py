"""Register an export as quarantined evidence without trusting its approval."""
import hashlib
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from rest_framework.exceptions import ValidationError
from backend.api.permissions import require_record_scope
from backend.apps.evidence.models import Evidence
from backend.apps.evidence.services import create_version,validate_upload
from backend.apps.records.scopes import lock_scope,touch_scope
from backend.apps.records.revisions import capture_revision
from .models import ExportJob,GeneratedEvidence

def generated_provenance(asset):
    item=GeneratedEvidence.objects.filter(evidence=asset).first()
    if item:
        from backend.apps.records.examinations import has_confidential_exams
        return {**item.source,'confidential_examinations':has_confidential_exams(item.job.frozen_snapshot.payload)}
    from backend.apps.records.models import StudyRecordLink,LegacyRecordImport
    link=StudyRecordLink.objects.filter(target_id=asset.pk,active=True).select_related('source').first()
    if link:return link.source.payload.get('generated_source')
    imported=LegacyRecordImport.objects.filter(resource='evidence',target_id=asset.pk).first()
    return imported.provenance.get('record',{}).get('generated_source') if imported else None

@transaction.atomic
def register_generated_evidence(job,user):
    scope=job.workspace if job.workspace_id else job.study
    lock_scope(scope);require_record_scope(user,scope,write=True)
    job=ExportJob.objects.select_for_update().get(pk=job.pk)
    from backend.apps.records.access import export_accessible
    if not export_accessible(user,job,write=True):
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied('Write access to the exported courses is required to register their evidence.')
    prior=GeneratedEvidence.objects.filter(job=job).first()
    if prior:return prior
    if job.status!='succeeded' or not job.artifact or job.kind=='study-backup':
        raise ValidationError('Only completed document exports can be saved as evidence. Study backups are excluded.')
    if job.artifact_size<=0 or job.artifact_size>settings.MAX_EVIDENCE_BYTES:
        raise ValidationError('The generated document exceeds the evidence upload limit.')
    try:
        with job.artifact.open('rb') as stream:raw=stream.read(settings.MAX_EVIDENCE_BYTES+1)
    except OSError as exc:raise ValidationError('The generated document is missing from storage.') from exc
    if len(raw)!=job.artifact_size or hashlib.sha256(raw).hexdigest()!=job.artifact_sha256:
        raise ValidationError('The generated document failed checksum verification.')
    upload=SimpleUploadedFile(job.filename or f'{job.kind}.{job.format}',raw)
    validate_upload(upload)
    snapshot=job.frozen_snapshot
    source={'export_job':str(job.pk),'snapshot':str(snapshot.pk),'snapshot_hash':snapshot.content_hash,'revision':snapshot.revision,'source_approved':snapshot.approved,'artifact_sha256':job.artifact_sha256,'dataset_id':str(job.dataset_id) if job.dataset_id else None,'kind':job.kind,'format':job.format,'scope':job.scope,'selection_id':job.selection_id,'course_id':str(job.course_id) if job.course_id else None}
    from backend.apps.records.examinations import has_confidential_exams
    source['confidential_examinations']=has_confidential_exams(snapshot.payload)
    asset=Evidence.objects.create(**({'workspace':scope} if job.workspace_id else {'study':scope}),title=f'{job.kind} · {job.filename or job.pk}',code=f'GEN-{job.pk}',description='',created_by=user)
    written=None
    try:
        version=create_version(asset,upload,user);written=version.file
        item=GeneratedEvidence.objects.create(job=job,evidence=asset,source=source,created_by=user)
        asset.refresh_from_db();capture_revision(asset,user)
        touch_scope(scope,user,asset,'evidence.generated')
        return item
    except Exception:
        if written:written.storage.delete(written.name)
        raise
