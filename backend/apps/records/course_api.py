"""Course-specific actions composed into the existing course endpoint."""
from copy import deepcopy
from drf_spectacular.utils import extend_schema,OpenApiTypes
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError,PermissionDenied,NotFound
from django.contrib.auth import get_user_model
from django.db import transaction
from backend.api.permissions import require_workspace_access,accessible_workspaces,require_course_access,accessible_courses
from .models import CourseWorkflow,CourseWorkflowComment,CourseExamination
from .course_workflow import workflow_payload,milestone_issues,stage_submit,stage_review,source_options,can_assign

class StageInput(serializers.Serializer):stage=serializers.ChoiceField(choices=['specification','complete_file'])
class StageReviewInput(StageInput):
    approved=serializers.BooleanField()
    comment=serializers.CharField(max_length=5000,allow_blank=True,default='')
class AssignmentInput(serializers.Serializer):
    assigned_to=serializers.UUIDField(allow_null=True,required=False)
    reviewer=serializers.UUIDField(allow_null=True,required=False)
    due_at=serializers.DateTimeField(allow_null=True,required=False)
    assignment_revision=serializers.IntegerField(min_value=1)

class CourseWorkflowActions:
    def workflow_course(self,request,mutate=False):
        from backend.api.views import check_revision
        obj=self.get_object()
        if not obj.workspace_id:raise ValidationError('Use the original independent course offering for workflow actions.')
        if mutate:
            from backend.apps.academics.models import CourseRecord
            from backend.apps.records.scopes import lock_scope
            lock_scope(obj.workspace)
            obj=CourseRecord.objects.select_for_update(of=('self',)).select_related('workspace','study').get(pk=obj.pk)
            check_revision(request,obj)
        require_course_access(request.user,obj)
        return obj
    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get'])
    def workflow(self,request,pk=None):return Response(workflow_payload(self.workflow_course(request),request.user))
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'])
    def validate(self,request,pk=None):
        stage=request.data.get('milestone','specification');issues=milestone_issues(self.workflow_course(request),stage)
        return Response({'ready':not issues,'issues':issues,'milestone':stage})
    @extend_schema(request=AssignmentInput,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def assignment(self,request,pk=None):
        from backend.api.views import Conflict
        course=self.workflow_course(request,True);require_workspace_access(request.user,course.workspace,write=True)
        # Scoped administrators coordinate task metadata without changing academic revisions.
        data=AssignmentInput(data=request.data);data.is_valid(raise_exception=True);values=data.validated_data
        coordinator=can_assign(request.user,course.workspace)
        if not coordinator:raise PermissionDenied('A faculty/program administrator assigns responsibility and review.')
        task,_=CourseWorkflow.objects.get_or_create(course=course)
        if task.revision!=values['assignment_revision']:raise Conflict('The assignment changed. Refresh before saving.')
        for name,approve in (('assigned_to',False),('reviewer',True)):
            if name not in values:continue
            key=values[name];person=get_user_model().objects.filter(pk=key,is_active=True).first() if key else None
            if key and not person:raise ValidationError({name:'Choose an active eligible user.'})
            if person:require_workspace_access(person,course.workspace,write=not approve,approve=approve)
            if name=='assigned_to':course.assigned_to=person
            else:task.reviewer=person
        if task.reviewer_id and task.reviewer_id==course.assigned_to_id:raise ValidationError('Author and reviewer must be different people.')
        from .models import RecordRevision
        if task.reviewer_id and (task.reviewer_id==course.created_by_id or RecordRevision.objects.filter(resource='courses',record_id=course.pk,created_by_id=task.reviewer_id).exists()):raise ValidationError('A contributor to this course cannot be assigned as its independent reviewer.')
        if 'due_at' in values:task.due_at=values['due_at']
        course.save(update_fields=['assigned_to','updated_at']);task.revision+=1;task.save()
        from backend.apps.records.scopes import touch_scope
        touch_scope(course.workspace,request.user,task,'course.assignment_changed')
        return Response(workflow_payload(course,request.user))
    @extend_schema(request=StageInput,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='stage-submit')
    @transaction.atomic
    def stage_submit(self,request,pk=None):
        course=self.workflow_course(request,True);data=StageInput(data=request.data);data.is_valid(raise_exception=True)
        stage_submit(course,request.user,data.validated_data['stage']);return Response(workflow_payload(course,request.user))
    @extend_schema(request=StageReviewInput,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='stage-review')
    @transaction.atomic
    def stage_review(self,request,pk=None):
        course=self.workflow_course(request,True);data=StageReviewInput(data=request.data);data.is_valid(raise_exception=True)
        stage_review(course,request.user,**data.validated_data);return Response(workflow_payload(course,request.user))
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='workflow-comment')
    @transaction.atomic
    def workflow_comment(self,request,pk=None):
        course=self.workflow_course(request,True)
        from backend.api.permissions import can_access_course
        if not (can_access_course(request.user,course,write=True) or can_access_course(request.user,course,approve=True)):raise PermissionDenied('Write or review capability is required.')
        class Input(serializers.Serializer):
            id=serializers.UUIDField(required=False)
            section=serializers.CharField(max_length=100,required=False)
            text=serializers.CharField(max_length=10000,required=False)
            resolved=serializers.BooleanField(required=False)
        data=Input(data=request.data);data.is_valid(raise_exception=True);values=data.validated_data
        if values.get('id'):
            obj=course.workflow_comments.filter(pk=values['id']).first()
            if not obj:raise NotFound('Comment unavailable.')
            obj.resolved=values.get('resolved',True);obj.resolved_by=request.user;obj.save()
        else:
            if not values.get('text') or not values.get('section'):raise ValidationError('Section and comment are required.')
            obj=CourseWorkflowComment.objects.create(course=course,section=values['section'],text=values['text'],created_by=request.user)
        from .scopes import touch_scope
        touch_scope(course.workspace,request.user,obj,'course.source_correction_requested' if values.get('section','').startswith('sources') else 'course.comment_changed')
        return Response(workflow_payload(course,request.user))
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get','post'])
    @transaction.atomic
    def examinations(self,request,pk=None):
        from .examinations import sync_examinations,can_access,exam_payload
        course=self.workflow_course(request,request.method=='POST')
        if request.method=='POST':
            require_course_access(request.user,course,write=True)
            entry=request.data.get('examination')
            if not isinstance(entry,dict) or not isinstance(entry.get('id'),str) or not entry['id'].strip():raise ValidationError('Provide an examination with a stable ID.')
            payload=deepcopy(course.payload);items=payload.setdefault('examinations',[])
            index=next((i for i,x in enumerate(items) if x.get('id')==entry['id']),None)
            if index is None:items.append(entry)
            else:items[index]=entry
            data=self.get_serializer(course,data={'payload':payload},partial=True);data.is_valid(raise_exception=True)
            course=data.save(revision=course.revision+1);self.record_revision(course)
            from .revisions import capture_revision
            capture_revision(course,request.user)
            return Response(self.get_serializer(course).data)
        rows=[]
        for exam in course.examinations.filter(archived=False):
            if not can_access(request.user,exam):continue
            row=exam_payload(exam)
            from .examinations import can_read_confidential
            row['history']=[{'id':str(version.pk),'revision':version.number,'payload':version.payload,'reviewed':version.reviews.filter(approved=True).exists()} for version in exam.history.order_by('-number') if can_read_confidential(request.user,course.workspace) or not version.payload.get('confidential',True) and not version.payload.get('answer_keys')]
            rows.append(row)
        return Response({'results':rows})
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='examination-review')
    @transaction.atomic
    def examination_review(self,request,pk=None):
        from .examinations import decide_exam,can_access,exam_payload
        course=self.workflow_course(request,True)
        class Input(serializers.Serializer):
            examination_id=serializers.UUIDField()
            operation=serializers.ChoiceField(choices=['submit','approve','return'])
            comment=serializers.CharField(max_length=5000,allow_blank=True,default='')
        data=Input(data=request.data);data.is_valid(raise_exception=True);values=data.validated_data
        exam=course.examinations.select_for_update().filter(pk=values['examination_id'],archived=False).first()
        if not exam or not can_access(request.user,exam):raise NotFound('Examination unavailable.')
        decide_exam(exam,request.user,values['operation'],values['comment']);return Response(exam_payload(exam))
    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get'],url_path='examination-history')
    def examination_history(self,request,pk=None):
        from .examinations import can_access,exam_payload
        from backend.apps.academics.models import CourseRecord
        from backend.api.permissions import accessible_workspaces
        course=self.workflow_course(request)
        try:limit=int(request.query_params.get('limit',3))
        except ValueError:raise ValidationError('Use a numeric history limit.')
        if not 1<=limit<=30:raise ValidationError('History limit must be between 1 and 30.')
        offerings=accessible_courses(request.user).filter(course_code=course.course_code,workspace__in=accessible_workspaces(request.user),workspace__faculty_id=course.workspace.faculty_id,workspace__program_id=course.workspace.program_id).exclude(pk=course.pk).select_related('workspace').order_by('-workspace__academic_year','-created_at')
        if request.query_params.get('academic_year'):offerings=offerings.filter(workspace__academic_year=request.query_params['academic_year'])
        import re
        def period(item):
            match=re.search(r'\d{4}',item.workspace.academic_year)
            return (int(match.group()) if match else 0,{'year':0,'fall':1,'spring':2,'summer':3}.get(item.workspace.semester,0))
        ordered=[item for item in sorted(offerings,key=period,reverse=True) if period(item)<period(course)]
        mode=request.query_params.get('mode','offerings')
        if mode not in ('offerings','years'):raise ValidationError('Choose offerings or years for examination history.')
        if mode=='years':
            years=list(dict.fromkeys(item.workspace.academic_year for item in ordered))[:limit]
            ordered=[item for item in ordered if item.workspace.academic_year in years];available=len(years)
        else:ordered=ordered[:limit];available=len(ordered)
        rows=[{'course_id':str(x.pk),'academic_year':x.workspace.academic_year,'semester':x.workspace.semester,'examinations':[exam_payload(e) for e in x.examinations.filter(archived=False) if can_access(request.user,e)]} for x in ordered]
        return Response({'mode':mode,'offerings':rows,'count':len(rows),'requested':limit,'has_fewer_than_requested':available<limit})

    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get'])
    def alignment(self,request,pk=None):
        course=self.workflow_course(request);payload=course.payload
        clos={row['id']:row for row in payload.get('clos',[]) if row.get('clo_text','').strip()}
        topics=[{'topic_id':row.get('id'),'week':row.get('week'),'topic':row.get('topic'),'clo_ids':row.get('clo_ids',[])} for row in payload.get('schedule',[]) if row.get('topic','').strip()]
        links=[]
        for key,row in clos.items():
            pairs=list(row.get('plo_links',[]))
            if row.get('po_code') and row['po_code'] not in {p.get('code') for p in pairs}:pairs.insert(0,{'code':row['po_code'],'text':row.get('po_text',''),'source_revision':payload.get('sources',{}).get('program_revision')})
            links.append({'clo_id':key,'clo_code':row.get('clo_code'),'clo_text':row.get('clo_text'),'plos':pairs})
        assessed={key for a in payload.get('assessments',[]) if not a.get('archived') for key in a.get('clo_ids',[])}
        taught={key for t in topics for key in t['clo_ids']}
        return Response({'course_revision':course.revision,'source_revision':payload.get('sources',{}).get('program_revision'),'topic_clo':topics,'clo_plo':links,'assessment_clo':[{'assessment_key':a.get('key'),'clo_ids':a.get('clo_ids',[])} for a in payload.get('assessments',[]) if not a.get('archived')],'topic_plo_projection':[{'topic_id':t['topic_id'],'plo_codes':sorted({p['code'] for row in links if row['clo_id'] in t['clo_ids'] for p in row['plos']}),'derived':True} for t in topics],'untaught_clos':sorted(set(clos)-taught),'unassessed_clos':sorted(set(clos)-assessed),'interpretation':'Planned coverage is not evidence of student attainment.'})
