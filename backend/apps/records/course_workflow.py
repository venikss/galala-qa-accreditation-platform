"""Course-only source, task and milestone services; historical decisions are immutable."""
import hashlib, json, re
from copy import deepcopy
from types import SimpleNamespace
from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError, PermissionDenied
from backend.api.permissions import accessible_workspaces, require_workspace_access
from backend.apps.records.models import RecordRevision
from backend.apps.records.scopes import scope_of, touch_scope

STAGES=('specification','complete_file')
PLANNING_KEYS=('schema_version','course_info','clos','schedule','assessments','course_matrix','teaching_topics','teaching_matrix','assessment_topics','assessment_matrix','textbooks','references','learning_resources','general_aims','sources','policy','timetable','outcome_links')

def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),default=str).encode()
def fingerprint(value):return hashlib.sha256(canonical(value)).hexdigest()
def normalize_period(value):return re.sub(r'\s+','',str(value)).replace('–','/').replace('—','/').replace('-','/')

def can_assign(user,workspace):
    return user.is_staff or user.memberships.filter(faculty=workspace.faculty,role__in=('faculty_admin','program_admin')).filter(Q(program__isnull=True)|Q(program=workspace.program)).exists()

def eligible_people(workspace,course=None):
    from django.contrib.auth import get_user_model
    from backend.api.permissions import WRITE_ROLES, APPROVE_ROLES
    people=get_user_model().objects.filter(is_active=True).filter(Q(is_staff=True)|Q(memberships__faculty=workspace.faculty)).distinct().order_by('username')
    result=[]
    authors=set(RecordRevision.objects.filter(resource='courses',record_id=course.pk).values_list('created_by_id',flat=True))|{course.created_by_id} if course else set()
    for person in people:
        write=accessible_workspaces(person,write=True).filter(pk=workspace.pk).exists()
        approve=person.pk not in authors and accessible_workspaces(person,approve=True).filter(pk=workspace.pk).exists()
        if write or approve:result.append({'id':str(person.pk),'username':person.username,'first_name':person.first_name,'last_name':person.last_name,'write':write,'approve':approve})
    return result

def source_revision(key,workspace,kind):
    from django.core.exceptions import ValidationError as DjangoError
    try:source=RecordRevision.objects.filter(pk=key,resource='datasets').first()
    except (ValueError,TypeError,DjangoError):source=None
    if not source or source.payload.get('kind')!=kind or not source.reviews.filter(approved=True).exists():raise ValidationError(f'Select an independently reviewed {kind} source revision.')
    source_workspace=source.payload.get('workspace')
    from .models import RecordWorkspace
    origin=RecordWorkspace.objects.filter(pk=source_workspace).first() if source_workspace else None
    if not origin or origin.faculty_id!=workspace.faculty_id or origin.program_id not in (None,workspace.program_id):raise ValidationError('The source does not belong to this faculty/program.')
    data=source.payload.get('payload',{})
    if kind in ('course_catalog','program_specification') and not data.get('evidence_versions'):raise ValidationError('The official catalog/program edition requires an accepted uploaded source document.')
    start=data.get('effective_from','');end=data.get('effective_until','')
    year=normalize_period(workspace.academic_year)
    if start and year<normalize_period(start) or end and year>normalize_period(end):raise ValidationError('The source edition does not apply to this academic period.')
    from backend.apps.academics.datasets import validate_dataset_sources
    validate_dataset_sources(SimpleNamespace(workspace=origin,workspace_id=origin.pk,study=None,payload=data))
    return source

def source_options(workspace,user):
    require_workspace_access(user,workspace)
    result={'can_manage_sources':can_assign(user,workspace),'can_assign':can_assign(user,workspace),'catalogs':[],'programs':[],'policies':[],'eligible_people':eligible_people(workspace),'context':{'faculty':str(workspace.faculty_id),'faculty_name':workspace.faculty.name,'program':str(workspace.program_id) if workspace.program_id else None,'program_name':workspace.program.name if workspace.program_id else '', 'academic_year':workspace.academic_year,'semester':workspace.semester}}
    from .models import RecordWorkspace
    compatible=RecordWorkspace.objects.filter(faculty_id=workspace.faculty_id).filter(Q(program__isnull=True)|Q(program_id=workspace.program_id))
    approved=RecordRevision.objects.filter(resource='datasets',reviews__approved=True,payload__kind__in=['course_catalog','program_specification','course_policy'],payload__workspace__in=[str(key) for key in compatible.values_list('pk',flat=True)]).distinct().order_by('-created_at')
    result['truncated']=approved.count()>1000
    for source in approved[:1000]:
        kind=source.payload.get('kind');bucket={'course_catalog':'catalogs','program_specification':'programs','course_policy':'policies'}.get(kind)
        if not bucket:continue
        try:source_revision(source.pk,workspace,kind)
        except ValidationError:continue
        result[bucket].append({'id':str(source.pk),'record_id':str(source.record_id),'revision':source.number,'title':source.payload.get('title',''),'period':source.payload.get('period',''),'payload':source.payload.get('payload',{})})
    return result

def validate_sources(course,require=False):
    pins=course.payload.get('sources',{})
    if not isinstance(pins,dict):raise ValidationError({'sources':'Source references must be an object.'})
    if not course.workspace_id:return
    for name,kind in (('catalog_revision','course_catalog'),('program_revision','program_specification'),('policy_revision','course_policy')):
        key=pins.get(name)
        if not key:
            if require and (name in ('catalog_revision','program_revision') or name=='policy_revision' and course.payload.get('policy',{}).get('profile')=='flexible'):raise ValidationError({f'sources.{name}':'Pin an approved official source edition before specification submission.'})
            continue
        source=source_revision(key,course.workspace,kind)
        if kind=='course_catalog':
            entries=source.payload.get('payload',{}).get('courses',[])
            entry=next((x for x in entries if x['code']==course.course_code),None)
            if not entry:raise ValidationError('The selected course is not in the pinned catalog edition.')
            info=course.payload.get('course_info',{})
            for source_field,target in (('title','course_name'),('credit_theoretical','credit_theoretical'),('credit_practical','credit_practical'),('credit_other','credit_other'),('department','department'),('level','academic_level'),('course_type','course_type')):
                expected=entry.get(source_field)
                if expected not in (None,'') and str(info.get(target,''))!=str(expected):raise ValidationError({f'course_info.{target}':'Official catalog information must match its pinned edition; request a source correction.'})
        if kind=='course_policy':
            policy=source.payload.get('payload',{})
            for field in ('profile','week_count','cognitive_levels','required_evidence','assessment_groups','reference','credit_maximum','fractional_credits','max_weekly_hours','required_examination_categories'):
                if field not in policy:continue
                actual=course.payload.get('policy',{}).get(field)
                expected=policy[field]
                if field in ('credit_maximum','max_weekly_hours'):
                    from decimal import Decimal,InvalidOperation
                    try:matches=Decimal(str(actual))==Decimal(str(expected))
                    except (InvalidOperation,ValueError,TypeError):matches=False
                else:matches=actual==expected
                if not matches:raise ValidationError({f'policy.{field}':'Academic policy must match the pinned approved edition.'})
        if kind=='program_specification':
            codes={x['code'] for x in source.payload.get('payload',{}).get('plos',[])}
            for index,clo in enumerate(course.payload.get('clos',[])):
                official={x['code']:x['text'] for x in source.payload.get('payload',{}).get('plos',[])}
                links=clo.get('plo_links',[]) or []
                if not isinstance(links,list):raise ValidationError({f'clos.{index}.plo_links':'Outcome links must be a list.'})
                linked=[str(x.get('code','')) for x in links if isinstance(x,dict)]
                if len(linked)!=len(links) or len(set(linked))!=len(linked) or any(code not in codes for code in linked):raise ValidationError({f'clos.{index}.plo_links':'Choose unique outcomes from the pinned program specification.'})
                if clo.get('po_code') and (clo['po_code'] not in official or clo.get('po_text')!=official[clo['po_code']]):raise ValidationError({f'clos.{index}.po_code':'The PLO code and wording must match the pinned program specification.'})
                for link in links:
                    if link.get('text')!=official[link['code']] or link.get('source_revision') not in (None,'',str(source.pk)):raise ValidationError({f'clos.{index}.plo_links':'PLO links must preserve wording and source revision.'})

def stage_snapshot(course,stage):
    payload=deepcopy(course.payload)
    if stage=='specification':
        # Reports, actual attainment and evidence collected later do not invalidate planning approval.
        if '_intake_sources' in payload:
            payload['_intake_sources']=[item for item in payload['_intake_sources'] if item.get('kind') in ('course_specification','schedule')]
            if not payload['_intake_sources']:payload.pop('_intake_sources')
        payload={key:value for key,value in payload.items() if key not in ('course_report','_supporting_evidence','blueprint_written','examinations','results','improvement_actions','_evidence_na','timetable')}
    result={'course_id':str(course.pk),'course_code':course.course_code,'title':course.title,'workspace':str(course.workspace_id or ''),'payload':payload}
    if stage=='complete_file':
        result['examinations']=[{'id':str(x.pk),'revision':x.revision,'payload':x.payload,'approved_revision':x.approved_revision} for x in sorted((exam for exam in course.examinations.all() if not exam.archived),key=lambda exam:str(exam.pk))]
        from backend.apps.improvement.models import ImprovementAction
        from .revisions import record_payload
        from .scopes import owner_filter
        result['actions']=[]
        for task in ImprovementAction.objects.filter(pk__in=payload.get('course_report',{}).get('improvement_action_ids',[]),**owner_filter(scope_of(course))).select_related('owner','assigned_to','created_by').order_by('pk'):
            item=record_payload(task);owner=task.owner or task.assigned_to or task.created_by
            item['owner_name']=(owner.get_full_name() or owner.username) if owner else ''
            result['actions'].append(item)

    return result

def stage_state(course,stage):
    digest=fingerprint(stage_snapshot(course,stage))
    decisions=[decision for decision in course.stage_decisions.all() if decision.stage==stage and decision.content_hash==digest and (stage!='complete_file' or decision.course_revision==course.revision)]
    decision=max(decisions,key=lambda item:item.created_at) if decisions else None
    return {'state':decision.state if decision else 'draft','content_hash':digest,'course_revision':course.revision,'decision_id':str(decision.pk) if decision else None,'approved_course_revision':decision.course_revision if decision and decision.state=='approved' else None,'comment':decision.comment if decision else ''}

def milestone_issues(course,stage):
    if stage not in STAGES:raise ValidationError('Choose specification or complete_file.')
    issues=[]
    def issue(code,path,message,tab=None):
        aliases={'course-info':'course_info','assessment':'assessments','report':'course_report'}
        head,separator,tail=path.partition('.')
        path=aliases.get(head,head)+(separator+tail if separator else '')
        item={'code':code,'severity':'error','milestone':stage,'field_path':path,'document':'course-spec' if stage=='specification' else 'all','message':str(message)}
        if tab:item['tab']=tab
        issues.append(item)
    def flatten_source(detail,prefix='sources'):
        if isinstance(detail,dict):
            for key,value in detail.items():flatten_source(value,key if '.' in key else prefix+'.'+key)
        elif isinstance(detail,list):
            for value in detail:flatten_source(value,prefix)
        else:issue('source_validation',prefix,str(detail),'/course-info')
    info=course.payload.get('course_info',{})
    if course.workspace_id and normalize_period(info.get('academic_year',''))!=normalize_period(course.workspace.academic_year):issue('offering_period','course_info.academic_year','Use the offering academic year.')
    if info.get('course_code')!=course.course_code:issue('course_identity','course_info.course_code','Course identity differs from the offering.')
    try:
        from backend.models.course_data import FullCourseData
        from backend.generators.common import enforce_valid
        enforce_valid(FullCourseData.model_validate(course.payload),document_key='course-spec' if stage=='specification' else 'all')
    except Exception as exc:
        detail=getattr(exc,'detail',None)
        if isinstance(detail,dict) and isinstance(detail.get('issues'),list):
            for entry in detail['issues']:
                issue(str(entry.get('key','content_validation')),str(entry.get('key','payload')),entry.get('message','Correct this course field.'),entry.get('tab'))
        else:issue('content_validation','payload','The course payload structure requires correction.','/course-info')
    try:validate_sources(course,require=True)
    except ValidationError as exc:flatten_source(exc.detail)
    if stage=='complete_file':
        if stage_state(course,'specification')['state']!='approved':issue('specification_approval','specification','Approve the current planning snapshot first.')
        report=course.payload.get('course_report',{})
        not_delivered=report.get('delivery_status') in ('not_delivered','zero_enrollment') and bool(str(report.get('not_applicable_reason','')).strip())
        required_categories=course.payload.get('policy',{}).get('required_examination_categories',['midterm','final_written','final_practical','final_oral','practical','oral'])
        if not not_delivered:
            from decimal import Decimal,InvalidOperation
            examined={exam.payload.get('assessment_key') for exam in course.examinations.filter(archived=False)}
            for index,activity in enumerate(course.payload.get('assessments',[])):
                if activity.get('archived'):continue
                try:weighted=Decimal(str(activity.get('percentage',''))) > 0
                except (InvalidOperation,ValueError):weighted=False
                if weighted and (activity.get('category') in required_categories or activity.get('key') in required_categories) and activity.get('key') not in examined:
                    issue('missing_examination',f'assessments.{index}',f'Prepare and independently review an examination blueprint for {activity.get("label") or activity.get("key")}.','/blueprint')
        exam_indices={str(item.get('id')):index for index,item in enumerate(course.payload.get('examinations',[]))}
        for exam in course.examinations.filter(archived=False):
            from .examinations import validate_examination
            prefix=f'examinations.{exam_indices.get(exam.external_id,exam.external_id)}'
            for entry in validate_examination(exam):
                entry['field_path']=prefix+'.'+entry['field_path'];entry['tab']='/blueprint';issues.append(entry)
            if exam.approved_revision!=exam.revision:issue('examination_approval',prefix,'Review every examination revision before complete-file approval.','/blueprint')
        from backend.apps.academics.datasets import validate_dataset_sources
        try:
            refs=[item['version_id'] for group in course.payload.get('_supporting_evidence',{}).values() for item in group]
            validate_dataset_sources(SimpleNamespace(workspace=course.workspace,workspace_id=course.workspace_id,study=course.study,payload={'evidence_versions':refs}))
        except (ValidationError,KeyError) as exc:issue('evidence_unavailable','_supporting_evidence',getattr(exc,'detail',str(exc)))
        from backend.apps.improvement.models import ImprovementAction
        from .scopes import owner_filter
        action_ids=course.payload.get('course_report',{}).get('improvement_action_ids',[])
        if ImprovementAction.objects.filter(pk__in=action_ids,**owner_filter(scope_of(course))).count()!=len(action_ids):issue('improvement_reference','course_report.improvement_action_ids','Select available scoped improvement actions.')
        policy=course.payload.get('policy',{})
        for folder in policy.get('required_evidence',[]):
            if not course.payload.get('_supporting_evidence',{}).get(folder):
                rationale=course.payload.get('_evidence_na',{}).get(folder,'')
                if not rationale:issue('required_evidence',f'_supporting_evidence.{folder}',f'Attach required evidence for {folder} or record an approved N/A reason.')
    return issues

def workflow_payload(course,user):
    from .models import CourseWorkflow
    task=CourseWorkflow.objects.filter(course=course).first()
    return {'can_assign':can_assign(user,course.workspace) if course.workspace_id else False,'course_id':str(course.pk),'revision':course.revision,'assignment_revision':task.revision if task else 1,'assigned_to':str(course.assigned_to_id) if course.assigned_to_id else None,'reviewer':str(task.reviewer_id) if task and task.reviewer_id else None,'due_at':task.due_at if task else None,'sources':course.payload.get('sources',{}),'stages':{stage:stage_state(course,stage) for stage in STAGES},'issues':{stage:milestone_issues(course,stage) for stage in STAGES},'legacy_specification_review':course.approved_revision==course.revision and not course.stage_decisions.filter(state='approved',stage='complete_file',course_revision=course.revision).exists(),'eligible_people':eligible_people(course.workspace,course=course) if course.workspace_id else [],'comments':[{'id':str(x.pk),'section':x.section,'text':x.text,'resolved':x.resolved,'created_by':str(x.created_by_id)} for x in course.workflow_comments.order_by('created_at')]}

@transaction.atomic
def stage_submit(course,user,stage):
    from backend.api.permissions import require_course_access
    require_course_access(user,course,write=True)
    from .models import CourseStageDecision
    require_workspace_access(user,course.workspace,write=True)
    issues=milestone_issues(course,stage)
    if issues:raise ValidationError({'issues':issues})
    snapshot=stage_snapshot(course,stage);digest=fingerprint(snapshot)
    prior_qs=course.stage_decisions.filter(stage=stage,content_hash=digest)
    if stage=='complete_file':prior_qs=prior_qs.filter(course_revision=course.revision)
    prior=prior_qs.order_by('-created_at').first()
    if prior and prior.state in ('submitted','approved'):return prior
    item=CourseStageDecision.objects.create(course=course,stage=stage,state='submitted',course_revision=course.revision,content_hash=digest,snapshot=snapshot,created_by=user)
    touch_scope(course.workspace,user,item,'course.stage_submitted')
    return item

@transaction.atomic
def stage_review(course,user,stage,approved,comment):
    from .models import CourseStageDecision
    from .revisions import resource_for
    require_workspace_access(user,course.workspace,approve=True)
    if stage not in STAGES:raise ValidationError('Choose specification or complete_file.')
    if course.created_by_id==user.pk or RecordRevision.objects.filter(resource='courses',record_id=course.pk,created_by=user).exists():raise ValidationError('A different reviewer must review content they did not author.')
    task=getattr(course,'workflow_task',None)
    if task and task.reviewer_id and task.reviewer_id!=user.pk and not user.is_staff:raise PermissionDenied('This course is assigned to another reviewer.')
    snapshot=stage_snapshot(course,stage);digest=fingerprint(snapshot)
    last_qs=course.stage_decisions.filter(stage=stage,content_hash=digest)
    if stage=='complete_file':last_qs=last_qs.filter(course_revision=course.revision)
    last=last_qs.order_by('-created_at').first()
    if not last or last.state!='submitted':raise ValidationError('Submit the current stage snapshot before reviewing it.')
    if not approved and not comment.strip():raise ValidationError('Explain the corrections required.')
    if approved:
        issues=milestone_issues(course,stage)
        if issues:raise ValidationError({'issues':issues})
    item=CourseStageDecision.objects.create(course=course,stage=stage,state='approved' if approved else 'returned',course_revision=course.revision,content_hash=digest,snapshot=snapshot,comment=comment,created_by=user)
    # Generic approvals remain specification-only for compatibility; a complete-file
    # decision is separately required by new final package and selection controls.
    if approved:
        from .models import RecordReview
        version=RecordRevision.objects.filter(resource='courses',record_id=course.pk,number=course.revision).first()
        if version and not version.reviews.filter(approved=True).exists():RecordReview.objects.create(revision=version,approved=True,comment=f'{stage}: {comment}',created_by=user)
        course.approved_revision=course.revision;course.approved_by=user;course.save(update_fields=['approved_revision','approved_by'])
    touch_scope(course.workspace,user,item,'course.stage_reviewed')
    return item
