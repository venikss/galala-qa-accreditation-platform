"""Scoped inbox, idempotent reminders and a private durable email outbox."""
from datetime import timedelta
from urllib.parse import urlencode
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from backend.api.permissions import accessible_studies,accessible_workspaces
from .models import User,Notification,NotificationPreference,EmailDelivery

EMAIL_MESSAGES={
 'A study responsibility was assigned or updated: {{title}}.':'أُسندت أو حُدّثت مسؤولية في الدراسة: {{title}}.',
 'Academic work was assigned or updated: {{title}}.':'أُسند أو حُدّث عمل أكاديمي: {{title}}.',
 'A record is ready for independent review: {{title}}.':'سجل جاهز للمراجعة المستقلة: {{title}}.',
 'A record was reviewed and approved: {{title}}.':'تمت مراجعة السجل واعتماده: {{title}}.',
 'A record was returned for changes: {{title}}.':'أُعيد السجل لإجراء تعديلات: {{title}}.',
 'A study was submitted for review: {{title}}.':'أُرسلت الدراسة للمراجعة: {{title}}.',
 'A study decision was recorded: {{title}}.':'سُجل قرار بشأن الدراسة: {{title}}.',
 'A document export is ready: {{title}}.':'تصدير المستند جاهز: {{title}}.',
 'A document export failed: {{title}}.':'تعذر تصدير المستند: {{title}}.',
 'Work is due soon: {{title}}. Deadline: {{deadline}}.':'اقترب موعد تسليم العمل: {{title}}. الموعد: {{deadline}}.',
 'Work is overdue: {{title}}. Deadline: {{deadline}}.':'تأخر تسليم العمل: {{title}}. الموعد: {{deadline}}.',
}

def visible_notifications(user):
    return Notification.objects.filter(recipient=user).filter(Q(study_id__in=accessible_studies(user))|Q(workspace_id__in=accessible_workspaces(user))|Q(study__isnull=True,workspace__isnull=True))

def notification_visible(item):
    return item.recipient.is_active and visible_notifications(item.recipient).filter(pk=item.pk).exists()

def queue_email(user,subject,body,*,purpose='notification',notification=None):
    if not user.is_active or not user.email:return None
    item=EmailDelivery.objects.create(recipient=user,destination=user.email,subject=subject.replace('\r',' ').replace('\n',' ')[:240],body=body,purpose=purpose,notification=notification)
    def dispatch():
        from .tasks import deliver_email
        try:deliver_email.apply_async(args=[str(item.pk)],queue='celery',retry=False)
        except Exception:pass  # The database outbox is retried by the scheduler.
    transaction.on_commit(dispatch)
    return item


def notify(user,*,event_key,kind,message,params,scope=None,path='/home'):
    if not user.is_active:return None
    from backend.apps.records.models import RecordWorkspace
    scope_fields={'workspace':scope} if isinstance(scope,RecordWorkspace) else {'study':scope} if scope else {}
    item,created=Notification.objects.get_or_create(recipient=user,event_key=event_key,defaults={**scope_fields,'kind':kind,'message':message,'params':params,'action_url':path})
    if created and notification_visible(item):
        preference,_=NotificationPreference.objects.get_or_create(user=user)
        if preference.email_enabled:
            text=EMAIL_MESSAGES.get(message,message) if preference.language=='ar' else message
            values=dict(params)
            if preference.language=='ar' and kind=='export':
                names={'qualification-description':'توصيف المؤهل','program-specification':'توصيف البرنامج','program-report':'التقرير السنوي للبرنامج','self-study':'الدراسة الذاتية','review':'تقرير المراجعة','evidence-package':'حزمة الأدلة','study-backup':'نسخة الدراسة الاحتياطية','course-package':'ملف المقرر','course-spec':'توصيف المقرر','course-report':'تقرير المقرر','course-matrix':'مصفوفة المقرر','teaching-matrix':'مصفوفة التدريس','assessment-matrix':'مصفوفة التقييم','blueprint-written':'مخطط الاختبار التحريري'}
                values['title']=names.get(str(values.get('title','')),values.get('title',''))
            for key,value in values.items():text=text.replace('{{'+key+'}}',str(value))
            from django.conf import settings
            queue_email(user,'إشعار منصة الجودة بجامعة الجلالة' if preference.language=='ar' else 'Galala QA notification',text+'\n\n'+settings.PASSWORD_RESET_BASE_URL.rstrip('/')+path,notification=item)
    return item


def scope_reviewers(scope):
    from backend.apps.records.models import RecordWorkspace
    memberships=Q(memberships__faculty_id=scope.faculty_id,memberships__role__in=['reviewer','faculty_admin','program_admin'])
    if scope.program_id:memberships&=Q(memberships__program_id=scope.program_id)|Q(memberships__program__isnull=True)
    else:memberships&=Q(memberships__program__isnull=True)
    result=User.objects.filter(memberships,is_active=True).distinct()
    if not isinstance(scope,RecordWorkspace):result=User.objects.filter(Q(pk__in=result.values('pk'))|Q(studyassignment__study=scope,studyassignment__role='reviewer'),is_active=True).distinct()
    return result


def notify_for_event(event,obj,actor):
    from backend.apps.records.models import RecordWorkspace
    from backend.apps.studies.models import Study,StudyAssignment
    from backend.apps.improvement.models import ImprovementAction
    course=getattr(obj,'course',None)
    scope=obj if isinstance(obj,Study) else getattr(obj,'workspace',None) or getattr(obj,'study',None) or (getattr(course,'workspace',None) if course else None)
    if not scope:return
    title=str(getattr(obj,'title','') or (course.title if course else '') or (obj.study.title if isinstance(obj,StudyAssignment) else '') or getattr(obj,'code','') or 'Academic record')[:300]
    path=('/records/'+('improvement' if isinstance(obj,ImprovementAction) else 'courses')+'?'+urlencode({'faculty':scope.faculty_id,'program':scope.program_id or '', 'year':scope.academic_year,'semester':scope.semester})) if isinstance(scope,RecordWorkspace) else f'/studies/{scope.pk}'
    if isinstance(scope,RecordWorkspace):
        section={'academicdataset':'academic-data','courserecord':'courses','evidence':'evidence','improvementaction':'improvement','kpiobservation':'metrics','surveysummary':'metrics'}.get(obj._meta.model_name,'courses')
        path=f'/records/{section}?workspace={scope.pk}'
    people=[];kind='';message=''
    action=event.action
    if course and action=='course.assignment_changed':
        people=[u for u in (course.assigned_to,getattr(obj,'reviewer',None)) if u];kind='assignment';message='Academic work was assigned or updated: {{title}}.'
    elif course and action=='course.source_correction_requested':
        from backend.apps.records.course_workflow import can_assign
        people=[person for person in scope_reviewers(scope) if can_assign(person,scope)];kind='review_requested';message='A record was returned for changes: {{title}}.'
    elif course and action in ('course.stage_submitted','course.examination_submitted'):
        task=getattr(course,'workflow_task',None)
        people=[task.reviewer] if task and task.reviewer_id else scope_reviewers(scope)
        from backend.apps.records.models import RecordRevision
        author_ids=set(RecordRevision.objects.filter(resource='courses',record_id=course.pk).values_list('created_by_id',flat=True))|{course.created_by_id}
        people=[person for person in people if person.pk not in author_ids]
        kind='review_requested';message='A record is ready for independent review: {{title}}.'
    elif course and action in ('course.stage_reviewed','course.examination_reviewed'):
        people=[u for u in (course.assigned_to,course.created_by) if u];kind='record_decision'
        approved=getattr(obj,'state','')=='approved' or getattr(obj,'approved_revision',None)==getattr(obj,'revision',-1)
        message='A record was reviewed and approved: {{title}}.' if approved else 'A record was returned for changes: {{title}}.'
    elif isinstance(obj,StudyAssignment) and action in ('created','updated'):
        people=[obj.user];kind='assignment';message='A study responsibility was assigned or updated: {{title}}.'
    elif action=='record.submitted':
        people=scope_reviewers(scope);kind='review_requested';message='A record is ready for independent review: {{title}}.'
    elif action in ('record.approved','record.returned'):
        people=[u for u in (getattr(obj,'assigned_to',None),getattr(obj,'created_by',None)) if u]
        kind='record_decision';message='A record was reviewed and approved: {{title}}.' if action=='record.approved' else 'A record was returned for changes: {{title}}.'
    elif isinstance(obj,Study) and action in ('study.submitted','submitted'):
        people=scope_reviewers(scope);kind='study_review';message='A study was submitted for review: {{title}}.'
    elif isinstance(obj,Study) and action in ('study.approved','study.changes_requested','approved','changes_requested'):
        people=[obj.created_by];kind='study_decision';message='A study decision was recorded: {{title}}.'
    elif action=='review.created' and getattr(obj,'decision','')=='changes_requested':
        people=[scope.created_by];kind='study_decision';message='A study decision was recorded: {{title}}.';title=scope.title
    elif action in ('created','updated'):
        people=[u for u in (getattr(obj,'owner',None),getattr(obj,'assigned_to',None)) if u]
        kind='assignment';message='Academic work was assigned or updated: {{title}}.'
    for person in {u.pk:u for u in people if u and (actor is None or u.pk!=actor.pk)}.values():
        if not (accessible_workspaces(person) if isinstance(scope,RecordWorkspace) else accessible_studies(person)).filter(pk=scope.pk).exists():continue
        notify(person,event_key=str(event.pk),kind=kind,message=message,params={'title':title},scope=scope,path=path)


def export_notification(job):
    scope=job.workspace if job.workspace_id else job.study
    notify(job.created_by,event_key=f'export:{job.pk}:{job.status}',kind='export',message='A document export is ready: {{title}}.' if job.status=='succeeded' else 'A document export failed: {{title}}.',params={'title':job.kind},scope=scope,path=f'/studies/{job.study_id}/publishing' if job.study_id else '/records/courses')


def generate_deadline_reminders(today=None):
    from backend.apps.studies.models import StudyAssignment
    from backend.apps.records.revisions import resources
    today=today or timezone.localdate();created=0
    assignments=StudyAssignment.objects.filter(deadline__isnull=False,user__is_active=True).exclude(study__status='approved').select_related('user','study')
    items=[(r.user,r.study,r.deadline,r.study.title,'study-assignment:'+str(r.pk),f'/studies/{r.study_id}') for r in assignments]
    from backend.apps.improvement.models import ImprovementAction
    actions=ImprovementAction.objects.filter(deadline__isnull=False).exclude(status__in=['completed','impact_verified']).select_related('study','workspace','owner','assigned_to','created_by')
    for row in actions:
        scope=row.workspace if row.workspace_id else row.study
        if not row.workspace_id and row.study.status=='approved':continue
        user=row.owner or row.assigned_to or row.created_by
        items.append((user,scope,row.deadline,row.title,'action:'+str(row.pk),f'/records/improvement?workspace={row.workspace_id}' if row.workspace_id else f'/studies/{row.study_id}/improvement'))
    from backend.apps.records.models import CourseWorkflow
    from backend.apps.records.course_workflow import stage_state
    for task in CourseWorkflow.objects.filter(due_at__isnull=False,course__archived=False).select_related('course__workspace','course__assigned_to','course__created_by'):
        course=task.course
        if not course.workspace_id or stage_state(course,'complete_file')['state']=='approved':continue
        deadline=timezone.localdate(task.due_at)
        items.append((course.assigned_to or course.created_by,course.workspace,deadline,course.title,'course-workflow:'+str(task.pk),f'/records/courses?workspace={course.workspace_id}'))
    for user,scope,deadline,title,key,path in items:
        if not user or not user.is_active:continue
        preference,_=NotificationPreference.objects.get_or_create(user=user)
        days=(deadline-today).days
        if not preference.deadline_reminders or days>preference.due_soon_days:continue
        permitted=accessible_workspaces(user) if hasattr(scope,'semester') else accessible_studies(user)
        if not permitted.filter(pk=scope.pk).exists():continue
        overdue=days<0;event=f'reminder:{key}:{deadline}:'+('overdue:'+str(today) if overdue else 'due-soon')
        before=Notification.objects.filter(recipient=user,event_key=event).exists()
        notify(user,event_key=event,kind='overdue' if overdue else 'due_soon',message='Work is overdue: {{title}}. Deadline: {{deadline}}.' if overdue else 'Work is due soon: {{title}}. Deadline: {{deadline}}.',params={'title':title,'deadline':str(deadline),'resource':'assignment' if key.startswith('study-assignment:') else 'course_workflow' if key.startswith('course-workflow:') else 'action','record_id':key.split(':')[-1]},scope=scope,path=path)
        created+=not before
    return created


def reminder_is_current(item,preference):
    if item.kind not in ('due_soon','overdue'):return True
    if not preference.deadline_reminders:return False
    from backend.apps.studies.models import StudyAssignment
    from backend.apps.improvement.models import ImprovementAction
    if item.params.get('resource')=='course_workflow':
        from backend.apps.records.models import CourseWorkflow
        from backend.apps.records.course_workflow import stage_state
        row=CourseWorkflow.objects.filter(pk=item.params.get('record_id')).select_related('course').first()
        if not row or not row.due_at or str(timezone.localdate(row.due_at))!=item.params.get('deadline') or row.course.archived or stage_state(row.course,'complete_file')['state']=='approved':return False
        if (row.course.assigned_to_id or row.course.created_by_id)!=item.recipient_id:return False
        return True
    model=StudyAssignment if item.params.get('resource')=='assignment' else ImprovementAction
    row=model.objects.filter(pk=item.params.get('record_id')).first()
    if not row or str(row.deadline)!=item.params.get('deadline'):return False
    if getattr(row,'status','') in ('completed','impact_verified'):return False
    study=getattr(row,'study',None)
    if study and study.status=='approved':return False
    if item.kind=='due_soon' and (row.deadline-timezone.localdate()).days>preference.due_soon_days:return False
    return True
