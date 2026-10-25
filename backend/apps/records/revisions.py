import json
from django.core.serializers.json import DjangoJSONEncoder
from rest_framework.exceptions import ValidationError
from backend.apps.records.models import RecordRevision, RecordReview
from backend.apps.records.scopes import scope_of


def resources():
    from backend.apps.academics.models import CourseRecord,AcademicDataset
    from backend.apps.evidence.models import Evidence
    from backend.apps.improvement.models import KPIObservation,ImprovementAction,SurveySummary
    return {'courses':CourseRecord,'evidence':Evidence,'datasets':AcademicDataset,'kpis':KPIObservation,'actions':ImprovementAction,'surveys':SurveySummary}


def resource_for(obj):
    return next(key for key,model in resources().items() if isinstance(obj,model))


def record_payload(obj):
    data={field.name:field.value_from_object(obj) for field in obj._meta.fields if field.name not in ('created_at','updated_at')}
    if 'current_version' in data:
        data['version_ids']=[str(key) for key in obj.versions.values_list('pk',flat=True)]
        from backend.apps.publishing.generated_evidence import generated_provenance
        provenance=generated_provenance(obj)
        if provenance:data['generated_source']=provenance
    return json.loads(json.dumps(data,cls=DjangoJSONEncoder))


def capture_revision(obj,user):
    if not getattr(obj,'workspace_id',None): return
    obj.approved_revision=None; obj.approved_by=None;obj.submitted_revision=None
    obj.save(update_fields=['approved_revision','approved_by','submitted_revision','updated_at'])
    return RecordRevision.objects.create(resource=resource_for(obj),record_id=obj.pk,number=obj.revision,payload=record_payload(obj),created_by=user)


def approve_record(obj,user,comment=''):
    from backend.api.permissions import require_record_scope
    from backend.apps.records.scopes import touch_scope
    require_record_scope(user,scope_of(obj),approve=True)
    resource=resource_for(obj)
    if obj.submitted_revision!=obj.revision:raise ValidationError('Submit the current record revision for review first.')
    if obj.created_by_id==user.pk or RecordRevision.objects.filter(resource=resource,record_id=obj.pk,created_by=user).exists():
        raise ValidationError('A different reviewer must approve this record.')
    revision=RecordRevision.objects.get(resource=resource,record_id=obj.pk,number=obj.revision)
    if resource=='evidence':
        from backend.apps.academics.datasets import validate_dataset_sources
        from types import SimpleNamespace
        if not obj.current_version_id: raise ValidationError('Accepted source evidence is required before review.')
        validate_dataset_sources(SimpleNamespace(study=obj.study,workspace=obj.workspace,workspace_id=obj.workspace_id,payload={'evidence_versions':[str(obj.current_version_id)]}))
    elif resource=='courses':
        # A reviewed file must contain its identity and specification inputs.
        from .course_workflow import validate_sources,normalize_period
        if obj.workspace_id and normalize_period(obj.payload.get('course_info',{}).get('academic_year',''))!=normalize_period(obj.workspace.academic_year):raise ValidationError('The course academic year must match its offering.')
        validate_sources(obj,require=str(obj.payload.get('version','1'))!='1' or obj.payload.get('policy',{}).get('profile')=='flexible')
        from backend.generators.common import enforce_valid
        from backend.models.course_data import FullCourseData
        try: enforce_valid(FullCourseData.model_validate(obj.payload),document_key='course-spec')
        except Exception as exc: raise ValidationError('Complete the course specification validation before review.') from exc
        from backend.apps.academics.datasets import validate_dataset_sources
        from types import SimpleNamespace
        ids=[ref['version_id'] for group in obj.payload.get('_supporting_evidence',{}).values() for ref in group]
        validate_dataset_sources(SimpleNamespace(study=obj.study,workspace=obj.workspace,workspace_id=obj.workspace_id,payload={'evidence_versions':list(set(ids))}))
    elif resource=='actions' and obj.status=='completed' and not obj.impact_reviewed_by_id:
        raise ValidationError('Verify the measured impact before reviewing a completed action.')
    if resource=='courses':
        from .course_workflow import stage_snapshot,fingerprint
        from .models import CourseStageDecision
        planning=stage_snapshot(obj,'specification')
        if not obj.stage_decisions.filter(stage='specification',state='approved',content_hash=fingerprint(planning)).exists():
            CourseStageDecision.objects.create(course=obj,stage='specification',state='approved',course_revision=obj.revision,content_hash=fingerprint(planning),snapshot=planning,comment=comment,created_by=user)
    RecordReview.objects.create(revision=revision,approved=True,comment=comment,created_by=user)
    obj.approved_revision=obj.revision;obj.approved_by=user
    obj.save(update_fields=['approved_revision','approved_by','updated_at'])
    touch_scope(scope_of(obj),user,obj,'record.approved')
    return obj
