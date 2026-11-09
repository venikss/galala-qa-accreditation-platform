import hashlib,json
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from backend.api.permissions import accessible_workspaces,require_workspace_access
from backend.apps.records.models import RecordSnapshot
from backend.apps.academics.models import CourseRecord
from backend.apps.evidence.models import EvidenceVersion
from backend.apps.publishing.models import ExportJob
from backend.apps.publishing.tasks import canonical_bytes,dispatch_export
from backend.apps.studies.services import plain

@transaction.atomic
def create_course_export(user,data):
    workspace=get_object_or_404(accessible_workspaces(user).select_for_update(),pk=data.pop('workspace_id'))
    course=get_object_or_404(CourseRecord.objects.select_for_update(),pk=data['course_id'],workspace=workspace)
    from backend.api.permissions import require_course_access
    require_course_access(user,course)
    if ExportJob.objects.filter(created_by=user,status__in=('queued','running')).count()>=5:
        raise ValidationError('Five document requests are already pending. Wait for them to finish.')
    from .course_workflow import stage_state,stage_snapshot,milestone_issues
    from .examinations import can_read_confidential,restricted_version_ids
    if not can_read_confidential(user,workspace) and course.examinations.exists():
        raise ValidationError('Examination capability is required to export a package containing confidential examination material.')
    if data['approved_only']:
        stage='specification' if data.get('kind')=='course-spec' else 'complete_file'
        if stage_state(course,stage)['state']!='approved':raise ValidationError(f'Approve the current {stage} snapshot before requesting an approved export.')
        issues=milestone_issues(course,stage)
        if issues:raise ValidationError({'issues':issues})
    from backend.documents.registry import source_registry
    from backend.apps.academics.datasets import validate_dataset_sources
    from types import SimpleNamespace
    ids=[ref['version_id'] for group in course.payload.get('_supporting_evidence',{}).values() for ref in group]
    ids.extend(ref['version_id'] for exam in course.payload.get('examinations',[]) for ref in exam.get('evidence',[]))
    ids=list(set(ids))
    validate_dataset_sources(SimpleNamespace(study=None,workspace=workspace,workspace_id=workspace.pk,payload={'evidence_versions':ids}))
    evidence=[]
    versions=EvidenceVersion.objects.filter(pk__in=ids,evidence__workspace=workspace).select_related('evidence')
    if len({str(v.pk) for v in versions})!=len(set(ids)):raise ValidationError('Source evidence must belong to this record workspace.')
    for version in versions:
        evidence.append({'id':str(version.evidence_id),'title':version.evidence.title,'versions':plain(version.evidence.versions.filter(pk=version.pk),['id','number','original_name','size','sha256','scan_status'])})
    payload={'record':{'title':course.title,'workspace':str(workspace.pk),'academic_year':workspace.academic_year,'semester':workspace.semester},'courses':plain(CourseRecord.objects.filter(pk=course.pk),['id','course_code','title','payload','revision']),'evidence':evidence,'template_registry':source_registry(),'workflow':{'specification':stage_state(course,'specification'),'complete_file':stage_state(course,'complete_file')},'sources':course.payload.get('sources',{}),'examinations':stage_snapshot(course,'complete_file').get('examinations',[]),'output_status':'approved' if data['approved_only'] else 'draft'}
    from .models import RecordRevision
    from .course_workflow import fingerprint
    payload['source_editions']={}
    for field,key in course.payload.get('sources',{}).items():
        if field not in ('catalog_revision','program_revision','policy_revision') or not key:continue
        source=RecordRevision.objects.filter(pk=key,resource='datasets').first()
        if source:payload['source_editions'][field]={'revision_id':str(source.pk),'record_id':str(source.record_id),'number':source.number,'content_hash':fingerprint(source.payload),'payload':source.payload}
    from backend.apps.improvement.models import ImprovementAction
    payload['actions']=stage_snapshot(course,'complete_file').get('actions',[])
    snapshot=RecordSnapshot.objects.create(workspace=workspace,revision=course.revision,payload=payload,content_hash=hashlib.sha256(canonical_bytes(payload)).hexdigest(),approved=bool(data['approved_only']),created_by=user)
    job=ExportJob.objects.create(workspace=workspace,record_snapshot=snapshot,created_by=user,**data)
    transaction.on_commit(lambda:dispatch_export(str(job.pk)))
    return job
