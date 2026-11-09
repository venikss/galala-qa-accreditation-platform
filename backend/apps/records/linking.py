"""Build study projections from explicitly reviewed immutable source revisions.

Private evidence bytes are reused, never moved. Existing study-owned records and
approved snapshots are left intact. Dependencies are remapped atomically.
"""
from copy import deepcopy
from django.db import transaction, IntegrityError
from rest_framework.exceptions import ValidationError,PermissionDenied
from backend.api.permissions import require_study_access,require_workspace_access
from backend.apps.records.models import RecordRevision,RecordReview,StudyRecordLink
from backend.apps.records.revisions import resources
from backend.apps.studies.services import touch_study


def reviewed_revision(resource,record_id,number=None):
    qs=RecordRevision.objects.filter(resource=resource,record_id=record_id)
    if number is not None: qs=qs.filter(number=number)
    for version in qs.order_by('-number'):
        if version.reviews.filter(approved=True).exists(): return version
    raise ValidationError('Review the source record before selecting it for a study.')


@transaction.atomic
def select_record(study,source,user,replace=False,trail=None,course_stage='specification',official_access=None):
    from backend.apps.studies.models import Study
    from backend.apps.evidence.models import EvidenceVersion
    from backend.apps.academics.models import CourseRevision,DatasetRevision
    study=Study.objects.select_for_update().get(pk=study.pk)
    require_study_access(user,study,write=True)
    model=resources().get(source.resource)
    if model is None: raise ValidationError('Unsupported shared record resource.')
    origin=model.objects.select_for_update().get(pk=source.record_id)
    from backend.apps.academics.models import CourseRecord
    from backend.apps.evidence.models import Evidence
    from backend.api.permissions import require_course_access
    from .access import require_evidence_access
    if isinstance(origin,CourseRecord):require_course_access(user,origin)
    if isinstance(origin,Evidence):require_evidence_access(user,origin)
    if not origin.workspace_id: raise ValidationError('Select a record from an independent record workspace.')
    delegated=False
    try:require_workspace_access(user,origin.workspace)
    except PermissionDenied:
        if not official_access:raise
        from .course_workflow import source_revision
        consumer=official_access['consumer']
        require_workspace_access(user,consumer)
        official=source_revision(official_access['revision'],consumer,official_access['kind'])
        if str(origin.workspace_id)!=str(official.payload.get('workspace')):raise PermissionDenied('The delegated official source scope does not match.')
        if source.resource=='datasets':
            if source.pk!=official.pk:raise PermissionDenied('Only the selected approved official source revision is delegated.')
        elif source.resource=='evidence':
            from backend.apps.evidence.models import EvidenceVersion
            permitted=EvidenceVersion.objects.filter(pk__in=official.payload.get('payload',{}).get('evidence_versions',[]),evidence_id=origin.pk,evidence__workspace=origin.workspace)
            if not permitted.exists() or not set(str(key) for key in permitted.values_list('pk',flat=True))<=set(source.payload.get('version_ids',[])):raise PermissionDenied('This evidence is not part of the approved official source edition.')
        else:raise PermissionDenied('Official source delegation does not grant access to other faculty records.')
        delegated=True
    workspace=origin.workspace
    if workspace.faculty_id!=study.faculty_id or (study.program_id and workspace.program_id not in (None,study.program_id)):
        raise ValidationError('The source record is outside the study faculty or program.')
    reviewer=source.reviews.filter(approved=True).order_by('-created_at').first()
    if reviewer is None: raise ValidationError('Review the source record before selecting it for a study.')
    existing=study.record_links.filter(source__resource=source.resource,source__record_id=source.record_id).select_related('source').first()
    selected_course=resources()['courses'].all_objects.filter(pk=existing.target_id).first() if existing and source.resource=='courses' else None
    same_stage=source.resource!='courses' or selected_course and selected_course.payload.get('_workflow_provenance',{}).get('stage','specification')==course_stage
    needs_versions=False
    if delegated and source.resource=='evidence' and existing:
        wanted=set(official.payload.get('payload',{}).get('evidence_versions',[]))&set(source.payload.get('version_ids',[]))
        needs_versions=not wanted<=set(existing.reference_map.get('versions',{}))
    if existing and existing.source_id==source.pk and existing.active and same_stage and not needs_versions:return existing
    if existing and existing.active and not replace and not needs_versions: raise ValidationError('The study already selects another version. Update its selection explicitly.')
    trail=set(trail or ())
    if source.pk in trail: raise ValidationError('Circular source record dependency.')
    trail.add(source.pk)
    data=deepcopy(source.payload)
    if delegated and source.resource=='evidence':
        allowed=set(official.payload.get('payload',{}).get('evidence_versions',[]))
        data['version_ids']=[key for key in data.get('version_ids',[]) if key in allowed]
        if data.get('current_version') not in allowed:data['current_version']=data['version_ids'][0]
    refs=deepcopy(existing.reference_map) if existing else {'versions':{},'evidence':{},'courses':{}}

    def evidence_reference(key):
        version=EvidenceVersion.objects.select_related('evidence').filter(pk=key).first()
        if not version or not version.evidence.workspace_id or version.scan_status!='accepted':
            raise ValidationError('Source evidence must be accepted before study selection.')
        candidate=next((r for r in RecordRevision.objects.filter(resource='evidence',record_id=version.evidence_id).order_by('-number') if str(key) in r.payload.get('version_ids',[]) and r.reviews.filter(approved=True).exists()),None)
        if candidate is None: raise ValidationError('Review the source evidence record before study selection.')
        link=select_record(study,candidate,user,trail=trail,official_access=official_access)
        mapped=link.reference_map['versions'].get(str(key))
        if not mapped: raise ValidationError('The selected evidence version is unavailable in its reviewed source.')
        refs['versions'][str(key)]=mapped;refs['evidence'][str(version.evidence_id)]=str(link.target_id)
        return mapped

    payload=data.get('payload',{})
    if source.resource=='courses':
        from .models import CourseStageDecision
        if course_stage not in ('specification','complete_file'):raise ValidationError('Choose a valid course approval scope.')
        decision=CourseStageDecision.objects.filter(course=origin,course_revision=source.number,stage=course_stage,state='approved').order_by('-created_at').first()
        if course_stage=='complete_file' and not decision:raise ValidationError('A complete course file requires an approved complete-file revision, not specification-only review.')
        if course_stage=='complete_file':
            from .examinations import can_read_confidential
            if not can_read_confidential(user,workspace) and origin.examinations.exists():raise ValidationError('Examination capability is required to select confidential course-file content.')
        editions={}
        from .course_workflow import source_revision
        for field,kind in (('catalog_revision','course_catalog'),('program_revision','program_specification'),('policy_revision','course_policy')):
            pinned=payload.get('sources',{}).get(field)
            if not pinned:continue
            official=source_revision(pinned,workspace,kind)
            access={'consumer':workspace,'revision':official.pk,'kind':kind}
            dataset_link=select_record(study,official,user,trail=trail,official_access=access)
            editions[field]={'source_revision_id':str(official.pk),'revision':official.number,'selected_dataset':str(dataset_link.target_id),'payload':deepcopy(official.payload.get('payload',{}))}
            # Copies are provenance, not a second mutable official data source.
            refs['versions'].update(dataset_link.reference_map.get('versions',{}));refs['evidence'].update(dataset_link.reference_map.get('evidence',{}))
            editions[field]['payload']['evidence_versions']=[refs['versions'][str(key)] for key in editions[field]['payload'].get('evidence_versions',[])]
        if editions:payload['_source_editions']=editions
        payload['_workflow_provenance']={'stage':course_stage,'decision_id':str(decision.pk) if decision else None,'source_revision':source.number,'content_hash':decision.content_hash if decision else None,'approved_by':str(decision.created_by_id) if decision else str(reviewer.created_by_id),'legacy_scope_warning':not bool(decision),'sources':deepcopy(payload.get('sources',{}))}
    if source.resource=='courses':
        from .examinations import can_read_confidential
        if payload.get('examinations') and not can_read_confidential(user,workspace):raise ValidationError('Examination capability is required to select confidential course content.')
        task_snapshots=[];mapped_tasks=[]
        for key in payload.get('course_report',{}).get('improvement_action_ids',[]):
            task_revision=reviewed_revision('actions',key)
            task_link=select_record(study,task_revision,user,trail=trail)
            mapped_tasks.append(str(task_link.target_id));task_snapshots.append({'source_record_id':str(key),'source_revision':task_revision.number,'selected_record_id':str(task_link.target_id)})
        if mapped_tasks:
            payload['course_report']['improvement_action_ids']=mapped_tasks
            payload['_improvement_action_provenance']=task_snapshots
        for exam in payload.get('examinations',[]):
            for item in exam.get('evidence',[]):
                old=str(item['version_id']);item['version_id']=evidence_reference(old);item['evidence_id']=refs['evidence'][str(item['evidence_id'])]
        for items in payload.get('_supporting_evidence',{}).values():
            for item in items:
                old=str(item['version_id']);item['version_id']=evidence_reference(old)
                item['evidence_id']=refs['evidence'][str(item['evidence_id'])]
    if source.resource=='datasets':
        payload['evidence_versions']=[evidence_reference(str(key)) for key in payload.get('evidence_versions',[])]
        if payload.get('course_id'):
            revision=reviewed_revision('courses',payload['course_id'],payload['course_revision'])
            link=select_record(study,revision,user,trail=trail)
            refs['courses'][str(payload['course_id'])]=str(link.target_id)
            payload['course_id']=str(link.target_id)
    if source.resource=='actions':data['impact_evidence']=[evidence_reference(str(key)) for key in data.get('impact_evidence',[])]
    allowed={field.name for field in model._meta.fields}-{'id','study','workspace','current_version','created_at','updated_at','version_ids','assigned_to'}
    values={key:value for key,value in data.items() if key in allowed}
    for field in model._meta.fields:
        if field.is_relation and field.name in values: values[field.attname]=values.pop(field.name)
    values.pop('approved_by_id',None)
    values.update(study=study,workspace=None,revision=source.number,approved_revision=source.number,approved_by=reviewer.created_by)
    values['archived']=False
    values['source_scope_key']=str(workspace.pk)
    # Record IDs remain stable when a user explicitly updates a study selection.
    try:
        with transaction.atomic():
            if existing:
                target=model.all_objects.select_for_update().get(pk=existing.target_id)
                for key,value in values.items():setattr(target,key,value)
                target.save()
            else:target=model.objects.create(**values)
    except IntegrityError as exc:
        raise ValidationError('A study-owned record already uses this identity. Keep it or select a different record.') from exc
    if source.resource=='evidence':
        from types import SimpleNamespace
        from backend.apps.academics.datasets import validate_dataset_sources
        current=data.get('current_version')
        if not current: raise ValidationError('Accepted source evidence is required before review.')
        validate_dataset_sources(SimpleNamespace(study=None,workspace=workspace,workspace_id=workspace.pk,payload={'evidence_versions':[current]}))
        for original in origin.versions.filter(pk__in=data.get('version_ids',[]),scan_status='accepted').order_by('number'):
            key=str(original.pk)
            if key not in refs['versions']:
                version=EvidenceVersion.objects.create(evidence=target,number=original.number,file=original.file.name,original_name=original.original_name,sha256=original.sha256,size=original.size,scan_status='accepted',scan_detail='Reviewed source version; original bytes and digest retained.',created_by=original.created_by)
                refs['versions'][key]=str(version.pk)
        target.current_version_id=refs['versions'].get(str(current));target.save(update_fields=['current_version','updated_at'])
        refs['evidence'][str(origin.pk)]=str(target.pk)
    elif source.resource=='courses':
        refs['courses'][str(origin.pk)]=str(target.pk)
        CourseRevision.objects.get_or_create(course=target,number=target.revision,defaults={'payload':target.payload,'created_by':source.created_by})
    elif source.resource=='datasets':
        DatasetRevision.objects.get_or_create(dataset=target,number=target.revision,defaults={'payload':data,'created_by':source.created_by})
    if existing:
        existing.source=source;existing.reference_map=refs;existing.created_by=user;existing.active=True;existing.save();link=existing
    else:link=StudyRecordLink.objects.create(study=study,source=source,target_id=target.pk,reference_map=refs,created_by=user)
    touch_study(study,user,link,'record.selected')
    return link
