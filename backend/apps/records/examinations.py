"""Examination records project the course payload without a competing mutable writer."""
from decimal import Decimal, InvalidOperation
from django.db import transaction
from rest_framework.exceptions import ValidationError,PermissionDenied
from .models import CourseExamination,ExaminationRevision,ExaminationReview
from .course_workflow import fingerprint
from backend.api.permissions import accessible_workspaces,require_workspace_access

def can_access(user,exam):
    from backend.api.permissions import can_access_course
    if not can_access_course(user,exam.course):return False
    workspace=exam.course.workspace
    if not workspace:return False
    if not accessible_workspaces(user).filter(pk=workspace.pk).exists():return False
    if not exam.payload.get('confidential',True):return True
    # Confidential papers and keys require active academic write/review capability.
    return user.is_staff or accessible_workspaces(user,write=True).filter(pk=workspace.pk).exists() or accessible_workspaces(user,approve=True).filter(pk=workspace.pk).exists()

def exam_payload(exam):
    return {'id':str(exam.pk),'external_id':exam.external_id,'course_id':str(exam.course_id),'course_code':exam.course.course_code,'revision':exam.revision,'submitted_revision':exam.submitted_revision,'approved_revision':exam.approved_revision,'payload':exam.payload,'academic_year':exam.course.workspace.academic_year,'semester':exam.course.workspace.semester}

def sync_examinations(course,user):
    if not course.workspace_id:return
    incoming=course.payload.get('examinations',[])
    if not isinstance(incoming,list):raise ValidationError('Examinations must be a list.')
    ids=[]
    for entry in incoming:
        if not isinstance(entry,dict) or not entry.get('id'):raise ValidationError('Each examination needs a stable ID.')
        key=str(entry['id'])
        if key in ids:raise ValidationError('Examination IDs must be unique.')
        ids.append(key)
        exam=CourseExamination.objects.filter(course=course,external_id=key).first()
        if exam:
            if fingerprint(exam.payload)==fingerprint(entry) and not exam.archived:continue
            exam.payload=entry;exam.revision+=1;exam.archived=False;exam.approved_revision=None;exam.approved_by=None;exam.submitted_revision=None;exam.save()
        else:exam=CourseExamination.objects.create(course=course,external_id=key,payload=entry,created_by=user)
        ExaminationRevision.objects.create(examination=exam,number=exam.revision,payload=entry,created_by=user)
    CourseExamination.objects.filter(course=course).exclude(external_id__in=ids).update(archived=True)

def validate_examination(exam):
    payload=exam.payload;course=exam.course.payload;issues=[]
    def issue(path,message):issues.append({'code':'examination_validation','field_path':path,'severity':'error','milestone':'examination','document':'blueprint-written','message':message})
    activities={x.get('key') or x.get('id'):x for x in course.get('assessments',[]) if not x.get('archived',False)}
    activity=activities.get(payload.get('assessment_key'))
    if not activity:issue('assessment_key','Choose an existing assessment activity.')
    for name in ('title','date','policy_reference'):
        if not str(payload.get(name,'')).strip():issue(name,'This field is required before examination submission.')
    try:
        duration=Decimal(str(payload.get('duration_minutes','')))
        if not duration.is_finite() or duration<=0 or duration!=duration.to_integral_value():raise ValueError()
    except (InvalidOperation,ValueError):issue('duration_minutes','Enter a positive examination duration.')
    topics={str(x.get('id',i)):x for i,x in enumerate(course.get('schedule',[])) if str(x.get('topic',x.get('topic_text',''))).strip()}
    clos={str(x.get('id',x.get('clo_code',''))):x for x in course.get('clos',[]) if x.get('clo_text','').strip()}
    rows=payload.get('questions',[]);identifiers=set();total=Decimal(0)
    if not rows:issue('questions','Add structured blueprint questions; an uploaded file alone cannot establish alignment.')
    try:
        from datetime import date
        date.fromisoformat(payload.get('date',''))
    except (TypeError,ValueError):issue('date','Enter a valid ISO examination date.')
    policy=course.get('policy',{})
    if policy.get('reference') and payload.get('policy_reference')!=policy['reference']:issue('policy_reference','Use the approved examination policy reference.')
    allowed=policy.get('cognitive_levels',[])
    for index,row in enumerate(rows):
        prefix=f'questions.{index}'
        if not isinstance(row,dict):
            issue(prefix,'Each blueprint question must be an object.');continue
        if not row.get('identifier') or row.get('identifier') in identifiers:issue(prefix+'.identifier','Question identifiers must be present and unique.')
        identifiers.add(row.get('identifier'))
        if row.get('topic_id') not in topics:issue(prefix+'.topic_id','Choose a named topic in the current Weekly Schedule.')
        if not isinstance(row.get('clo_ids'),list) or not row.get('clo_ids') or any(not isinstance(key,str) for key in row['clo_ids']) or not set(row['clo_ids'])<=set(clos):issue(prefix+'.clo_ids','Choose existing CLOs.')
        for field in ('format','cognitive_level'):
            if not row.get(field):issue(prefix+'.'+field,'Enter the question format and cognitive classification separately.')
        if allowed and row.get('cognitive_level') not in allowed:issue(prefix+'.cognitive_level','Use a level from the pinned academic policy.')
        try:
            marks=Decimal(str(row.get('marks','')))
            if not marks.is_finite() or marks<=0:raise ValueError()
            total+=marks
        except (ValueError,InvalidOperation):issue(prefix+'.marks','Enter positive finite marks.')
    if activity:
        try:
            maximum=Decimal(str(activity.get('max_marks') or activity.get('marks','')))
            if not maximum.is_finite() or maximum<=0 or total!=maximum:issue('questions','Question marks must equal the selected assessment maximum.')
        except InvalidOperation:issue('assessment_key','Record the selected assessment maximum marks.')
    from backend.apps.academics.datasets import validate_dataset_sources
    from types import SimpleNamespace
    try:validate_dataset_sources(SimpleNamespace(workspace=exam.course.workspace,workspace_id=exam.course.workspace_id,study=None,payload={'evidence_versions':[x['version_id'] for x in payload.get('evidence',[])]}))
    except (ValidationError,KeyError) as exc:issue('evidence','Examination evidence must be accepted, scoped and integrity checked.')
    return issues

def decide_exam(exam,user,operation,comment=''):
    from backend.api.permissions import require_course_access
    require_course_access(user,exam.course,write=operation=='submit',approve=operation!='submit')
    require_workspace_access(user,exam.course.workspace,approve=operation!='submit',write=operation=='submit')
    if operation=='submit':
        if exam.submitted_revision==exam.revision or exam.approved_revision==exam.revision:return
        issues=validate_examination(exam)
        if issues:raise ValidationError({'issues':issues})
        exam.submitted_revision=exam.revision;exam.save(update_fields=['submitted_revision'])
        from .scopes import touch_scope
        touch_scope(exam.course.workspace,user,exam,'course.examination_submitted');return
    if exam.approved_revision==exam.revision:
        if operation=='approve':return
        raise ValidationError('An approved examination needs a new amendment revision before it can be returned.')
    if exam.submitted_revision!=exam.revision:raise ValidationError('Submit the current examination revision first.')
    if exam.created_by_id==user.pk or exam.history.filter(created_by=user).exists():raise ValidationError('A different reviewer must review this examination.')
    if operation=='return' and not comment.strip():raise ValidationError('Explain the required corrections.')
    if operation=='approve':
        issues=validate_examination(exam)
        if issues:raise ValidationError({'issues':issues})
        exam.approved_revision=exam.revision;exam.approved_by=user
    else:exam.submitted_revision=None
    ExaminationReview.objects.create(revision=exam.history.get(number=exam.revision),approved=operation=='approve',comment=comment,created_by=user)
    exam.save()
    from .scopes import touch_scope
    touch_scope(exam.course.workspace,user,exam,'course.examination_reviewed')

def can_read_confidential(user,scope):
    from backend.apps.records.models import RecordWorkspace
    from backend.api.permissions import accessible_studies
    access=accessible_workspaces if isinstance(scope,RecordWorkspace) else accessible_studies
    return user.is_staff or access(user,write=True).filter(pk=scope.pk).exists() or access(user,approve=True).filter(pk=scope.pk).exists()

def has_confidential_exams(payload):
    return any(exam.get('confidential',True) or exam.get('answer_keys') for course in payload.get('courses',[]) for exam in course.get('payload',{}).get('examinations',[]))

def restricted_version_ids(user,scope):
    if not scope or can_read_confidential(user,scope):return set()
    from .scopes import owner_filter
    from backend.apps.academics.models import CourseRecord
    result=set()
    for course in CourseRecord.all_objects.filter(**owner_filter(scope)):
        payloads=[course.payload,*course.history.values_list('payload',flat=True)]
        for payload in payloads:
            for exam in payload.get('examinations',[]):
                if exam.get('confidential',True) or exam.get('answer_keys'):
                    result.update(str(x.get('version_id')) for x in exam.get('evidence',[]))
                    result.update(str(x.get('version_id')) for x in exam.get('answer_keys',[]))
    from backend.apps.evidence.models import Evidence
    from backend.apps.publishing.generated_evidence import generated_provenance
    for asset in Evidence.all_objects.filter(**owner_filter(scope)):
        provenance=generated_provenance(asset)
        if provenance and provenance.get('confidential_examinations'):result.update(str(key) for key in asset.versions.values_list('pk',flat=True))
    return result

def redact_course_payload(course,user,payload):
    from copy import deepcopy
    from .scopes import scope_of
    result=deepcopy(payload);scope=scope_of(course)
    if can_read_confidential(user,scope):return result
    denied=restricted_version_ids(user,scope)
    hidden=[x for x in result.get('examinations',[]) if x.get('confidential',True) or x.get('answer_keys')]
    result['examinations']=[x for x in result.get('examinations',[]) if not x.get('confidential',True) and not x.get('answer_keys')]
    if hidden:result['restricted_examinations_hidden']=True
    for folder,refs in result.get('_supporting_evidence',{}).items():result['_supporting_evidence'][folder]=[ref for ref in refs if str(ref.get('version_id')) not in denied]
    return result

def redact_snapshot(payload,user,scope):
    from copy import deepcopy
    from types import SimpleNamespace
    from backend.apps.records.models import RecordWorkspace
    result=deepcopy(payload)
    from backend.api.permissions import accessible_courses,course_scope_restricted
    from .access import restricted_course_evidence_ids
    if course_scope_restricted(user,scope):
        allowed={str(key) for key in accessible_courses(user).values_list('pk',flat=True)}
        result['courses']=[row for row in result.get('courses',[]) if str(row.get('id')) in allowed]
        result['datasets']=[row for row in result.get('datasets',[]) if not row.get('payload',{}).get('course_id') or str(row['payload']['course_id']) in allowed]
        assets=restricted_course_evidence_ids(user,scope)
        result['evidence']=[row for row in result.get('evidence',[]) if str(row.get('id')) not in assets]
    if can_read_confidential(user,scope):return result
    denied=restricted_version_ids(user,scope)
    for course in result.get('courses',[]):
        obj=SimpleNamespace(workspace=scope if isinstance(scope,RecordWorkspace) else None,workspace_id=scope.pk if isinstance(scope,RecordWorkspace) else None,study=None if isinstance(scope,RecordWorkspace) else scope)
        course['payload']=redact_course_payload(obj,user,course.get('payload',{}))
    result['evidence']=[item for item in result.get('evidence',[]) if not any(str(v.get('id')) in denied for v in item.get('versions',[]))]
    return result
