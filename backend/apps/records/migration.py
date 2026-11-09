"""Non-destructive, idempotent promotion of legacy study records to shared drafts."""
from copy import deepcopy
from django.db import transaction,IntegrityError
from rest_framework.exceptions import ValidationError
from backend.api.permissions import require_study_access,require_workspace_access
from .models import LegacyRecordImport,StudyRecordLink,CourseDefinition,RecordWorkspace
from .revisions import resources,record_payload,capture_revision

@transaction.atomic
def import_study_record(workspace,resource,original_id,user,trail=None):
    from backend.apps.evidence.models import EvidenceVersion
    from backend.apps.academics.models import CourseRevision,DatasetRevision
    from backend.apps.studies.services import audit
    require_workspace_access(user,workspace,write=True)
    workspace=RecordWorkspace.objects.select_for_update().get(pk=workspace.pk)
    model=resources().get(resource)
    if not model:raise ValidationError('Unsupported shared record resource.')
    origin=model.objects.select_for_update().filter(pk=original_id,study__isnull=False).first()
    if not origin:raise ValidationError('The original study record is unavailable.')
    from .access import require_course_related_write
    require_course_related_write(user,origin)
    require_study_access(user,origin.study,write=True)
    if (origin.study.faculty_id,origin.study.program_id,origin.study.academic_year)!=(workspace.faculty_id,workspace.program_id,workspace.academic_year):
        raise ValidationError('Legacy import must keep the same faculty, program and academic year.')
    if StudyRecordLink.objects.filter(target_id=origin.pk).exists():raise ValidationError('This record already has a shared original. Open its source record instead.')
    existing=LegacyRecordImport.objects.filter(workspace=workspace,resource=resource,original_id=origin.pk).first()
    if existing:return existing
    trail=set(trail or ())
    if (resource,origin.pk) in trail:raise ValidationError('Circular source record dependency.')
    trail.add((resource,origin.pk))
    data=deepcopy(record_payload(origin));refs={'versions':{},'courses':{},'evidence':{}}
    def map_evidence(key):
        version=EvidenceVersion.objects.filter(pk=key,evidence__study=origin.study).first()
        if not version:raise ValidationError('The original evidence reference is unavailable.')
        promoted=import_study_record(workspace,'evidence',version.evidence_id,user,trail)
        refs['evidence'][str(version.evidence_id)]=str(promoted.target_id)
        mapped=promoted.reference_map['versions'][str(key)];refs['versions'][str(key)]=mapped
        return mapped
    payload=data.get('payload',{})
    if resource=='courses':
        semester=payload.get('course_info',{}).get('semester','').lower()
        if semester and semester!=workspace.semester:raise ValidationError('Choose the course offering semester shown in the original course file.')
        for items in payload.get('_supporting_evidence',{}).values():
            for ref in items:
                old=ref['evidence_id'];ref['version_id']=map_evidence(ref['version_id']);ref['evidence_id']=refs['evidence'][str(old)]
    if resource=='datasets':
        payload['evidence_versions']=[map_evidence(key) for key in payload.get('evidence_versions',[])]
        if payload.get('course_id'):
            from backend.apps.academics.models import CourseRecord
            course=CourseRecord.objects.filter(pk=payload['course_id'],study=origin.study,revision=payload['course_revision']).first()
            if not course:raise ValidationError('Update stale course references before importing this dataset.')
            promoted=import_study_record(workspace,'courses',course.pk,user,trail)
            refs['courses'][str(course.pk)]=str(promoted.target_id)
            payload['course_id']=str(promoted.target_id);payload['course_revision']=1
    if resource=='actions':data['impact_evidence']=[map_evidence(key) for key in data.get('impact_evidence',[])]
    allowed={field.name for field in model._meta.fields}-{'id','study','workspace','source_scope_key','revision','current_version','created_at','updated_at','created_by','approved_by','approved_revision','submitted_revision','impact_reviewed_by','definition'}
    values={key:value for key,value in data.items() if key in allowed}
    for field in model._meta.fields:
        if field.is_relation and field.name in values:values[field.attname]=values.pop(field.name)
    values.update(workspace=workspace,study=None,created_by=user,revision=1)
    if resource=='actions' and values.get('status')=='impact_verified':values['status']='completed'
    try:
        with transaction.atomic():target=model.objects.create(**values)
    except IntegrityError as exc:raise ValidationError('A workspace record already uses this identity. Existing records were preserved.') from exc
    if resource=='evidence':
        for old in origin.versions.all().order_by('number'):
            version=EvidenceVersion.objects.create(evidence=target,number=old.number,file=old.file.name,original_name=old.original_name,sha256=old.sha256,size=old.size,scan_status=old.scan_status,scan_detail='Original immutable file reference retained during legacy import.',created_by=old.created_by)
            refs['versions'][str(old.pk)]=str(version.pk)
        target.current_version_id=refs['versions'].get(str(origin.current_version_id));target.save(update_fields=['current_version','updated_at'])
    elif resource=='courses':
        target.definition,_=CourseDefinition.objects.get_or_create(faculty=workspace.faculty,code=target.course_code,defaults={'title':target.title});target.save(update_fields=['definition','updated_at'])
        CourseRevision.objects.create(course=target,number=1,payload=target.payload,created_by=user)
    elif resource=='datasets':DatasetRevision.objects.create(dataset=target,number=1,payload=record_payload(target),created_by=user)
    capture_revision(target,user)
    imported=LegacyRecordImport.objects.create(workspace=workspace,resource=resource,original_id=origin.pk,target_id=target.pk,provenance={'study':str(origin.study_id),'record':record_payload(origin),'revision':origin.revision},reference_map=refs,created_by=user)
    audit(user,'record.legacy_imported',imported,origin.study,detail={'workspace':str(workspace.pk),'target':str(target.pk)})
    return imported
