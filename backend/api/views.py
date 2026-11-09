from rest_framework import serializers as schema_serializers
from backend.apps.records.revisions import resource_for
from drf_spectacular.utils import extend_schema,inline_serializer,OpenApiTypes
from backend.apps.records.scopes import scope_of,lock_scope,touch_scope
from backend.apps.records.revisions import capture_revision
from backend.api.permissions import accessible_workspaces,require_record_scope
import json
import hashlib
import uuid
from pathlib import Path
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.db import transaction, connection
from django.db.models import Q
from django.http import FileResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import viewsets, status, mixins
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError, NotFound
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from backend.api.serializers import *
from backend.apps.identity.serializers import AdministratorRoleSerializer
from backend.api.permissions import accessible_studies, require_study_access, require_scope
from backend.apps.studies.models import NarrativeRevision, StudySnapshot
from backend.apps.studies.services import audit, touch_study, initialize_applicability, readiness, build_snapshot, snapshot_payload
from backend.apps.academics.models import CourseRevision
from backend.apps.evidence.services import create_version, scan_version
from backend.apps.records.access import filter_course_related_records, require_course_related_write
from backend.apps.studies.access import require_indicator_write, require_assignment_manage

class Conflict(APIException):
    status_code=409
    default_detail='The record changed. Reload before saving.'


def check_revision(request, obj):
    expected=request.headers.get('If-Match','').strip('"')
    if expected!=str(obj.revision):
        raise Conflict({'detail':'Supply the current revision in If-Match before changing this record.','current_revision':obj.revision})


def uuid_filter(value):
    try: return uuid.UUID(str(value))
    except (TypeError,ValueError): raise ValidationError('Invalid study identifier.')

class LoginThrottle(AnonRateThrottle):
    scope='login'

@method_decorator(ensure_csrf_cookie,name='dispatch')
class CsrfView(APIView):
    permission_classes=[AllowAny]
    def get(self,request): return Response({'csrfToken':get_token(request)})

@method_decorator(csrf_protect,name='dispatch')
class LoginView(APIView):
    permission_classes=[AllowAny]
    throttle_classes=[LoginThrottle]
    def post(self,request):
        user=authenticate(request, username=request.data.get('username'), password=request.data.get('password'))
        if not user: raise ValidationError({'detail':'Invalid username or password.'})
        login(request,user)
        audit(user,'auth.login',user)
        return Response(user_payload(user))

class LogoutView(APIView):
    def post(self,request):
        audit(request.user,'auth.logout',request.user)
        logout(request); return Response(status=204)


def user_payload(user):
    return {'id':str(user.pk),'username':user.username,'first_name':user.first_name,'last_name':user.last_name,
        'is_staff':user.is_staff,'is_superuser':user.is_superuser,'email':user.email,'memberships':MembershipSerializer(user.memberships.all(),many=True).data}

class MeView(APIView):
    def get(self,request): return Response(user_payload(request.user))

class HealthView(APIView):
    permission_classes=[AllowAny]
    throttle_classes=[]
    def get(self,request):
        try:
            connection.ensure_connection(); connection.cursor().execute('SELECT 1'); db=True
        except Exception: db=False
        template_paths=[settings.BASE_DIR/'backend/templates/CourseSpec_Template.docx', settings.BASE_DIR/'backend/templates/CourseReport_Template.docx']
        templates=all(p.exists() for p in template_paths)
        return Response({'status':'ok' if db and templates else 'not_ready','database_ready':db,'templates_ready':templates},status=200 if db and templates else 503)

class UserViewSet(viewsets.ModelViewSet):
    serializer_class=UserSerializer
    def get_serializer_class(self):
        return PublicUserSerializer if self.action in ('list','retrieve') and not self.request.user.is_staff else UserSerializer
    http_method_names=['get','post','patch','head','options']
    def get_queryset(self):
        if getattr(self,'swagger_fake_view',False): return get_user_model().objects.none()
        if self.request.user.is_staff: return get_user_model().objects.all().order_by('username')
        faculties=self.request.user.memberships.values_list('faculty_id',flat=True)
        return get_user_model().objects.filter(Q(pk=self.request.user.pk)|Q(memberships__faculty_id__in=faculties)).distinct().order_by('username')
    def get_permissions(self):
        return [IsAdminUser()] if self.action not in ('list','retrieve') else super().get_permissions()
    def perform_create(self,serializer):
        obj=serializer.save(); audit(self.request.user,'user.created',obj)
    @transaction.atomic
    def update(self,request,*args,**kwargs):
        # Serialize administrator changes so concurrent edits cannot remove every admin.
        list(get_user_model().objects.filter(is_staff=True).order_by('pk').select_for_update())
        target=get_user_model().objects.select_for_update().get(pk=self.get_object().pk)
        if target.is_superuser and not request.user.is_superuser:raise PermissionDenied('Only a superuser can change a superuser account.')
        if request.data.get('is_active') is False and target.pk==request.user.pk:raise ValidationError('You cannot deactivate your own account.')
        if 'password' in request.data and target.pk==request.user.pk:raise ValidationError('Use My account to change your own password.')
        if request.data.get('is_active') is False and target.is_staff and not get_user_model().objects.filter(is_staff=True,is_active=True).exclude(pk=target.pk).exists():raise ValidationError('At least one active platform administrator must remain.')
        serializer=self.get_serializer(target,data=request.data,partial=kwargs.get('partial',False));serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get('is_active') is False and target.pk==request.user.pk:raise ValidationError('You cannot deactivate your own account.')
        obj=serializer.save();audit(request.user,'user.updated',obj,detail={'fields':[key for key in serializer.validated_data if key!='password'],'password_changed':'password' in serializer.validated_data})
        return Response(self.get_serializer(obj).data)

    @extend_schema(request=AdministratorRoleSerializer,responses=UserSerializer)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def administrator(self,request,pk=None):
        from backend.apps.identity.serializers import AdministratorRoleSerializer
        if not request.user.is_superuser:raise PermissionDenied('Only a superuser can grant or revoke platform administrator access.')
        list(get_user_model().objects.filter(is_staff=True).order_by('pk').select_for_update())
        target=get_user_model().objects.select_for_update().get(pk=self.get_object().pk)
        if target.pk==request.user.pk:raise ValidationError('You cannot change your own platform administrator access.')
        if target.is_superuser:raise ValidationError('Superuser privileges are managed in Django administration.')
        serializer=AdministratorRoleSerializer(data=request.data);serializer.is_valid(raise_exception=True)
        value=serializer.validated_data['is_staff']
        if target.is_staff!=value:
            target.is_staff=value;target.session_version+=1;target.save(update_fields=['is_staff','session_version'])
            audit(request.user,'user.administrator_access_changed',target,detail={'is_staff':value})
        return Response(UserSerializer(target).data)

class OrganizationViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        return [IsAdminUser()] if self.action not in ('list','retrieve') else super().get_permissions()
    def perform_create(self,serializer):
        obj=serializer.save(); audit(self.request.user,'organization.created',obj)
    def perform_update(self,serializer):
        obj=serializer.save(); audit(self.request.user,'organization.updated',obj)
    def perform_destroy(self,instance):
        raise ValidationError('Organization records must be retained for study provenance.')

class FacultyViewSet(OrganizationViewSet):
    serializer_class=FacultySerializer
    def get_queryset(self):
        if getattr(self,'swagger_fake_view',False): return Faculty.objects.none()
        qs=Faculty.objects.all()
        return qs if self.request.user.is_staff else qs.filter(pk__in=self.request.user.memberships.values('faculty_id'))

class ProgramViewSet(OrganizationViewSet):
    serializer_class=ProgramSerializer
    def get_queryset(self):
        if getattr(self,'swagger_fake_view',False): return Program.objects.none()
        qs=Program.objects.all()
        if self.request.user.is_staff: return qs
        scope=Q(pk__in=[])
        for m in self.request.user.memberships.all():
            scope|=Q(pk=m.program_id) if m.program_id else Q(faculty_id=m.faculty_id)
        return qs.filter(scope)

class MembershipViewSet(OrganizationViewSet):
    serializer_class=MembershipSerializer
    def get_queryset(self):
        if getattr(self,'swagger_fake_view',False): return Membership.objects.none()
        return Membership.objects.all() if self.request.user.is_staff else self.request.user.memberships.all()
    def perform_destroy(self,instance):
        audit(self.request.user,'membership.revoked',instance); instance.delete()

class FrameworkViewSet(viewsets.ReadOnlyModelViewSet):
    queryset=FrameworkVersion.objects.all(); serializer_class=FrameworkSerializer

class TemplateViewSet(viewsets.ReadOnlyModelViewSet):
    queryset=TemplateVersion.objects.all(); serializer_class=TemplateSerializer

class StudyViewSet(viewsets.ModelViewSet):
    serializer_class=StudySerializer
    def get_queryset(self): return accessible_studies(self.request.user).select_related('faculty','program','framework','template')
    @transaction.atomic
    def perform_create(self,serializer):
        obj=serializer.save(created_by=self.request.user,collection_plan_required=True); initialize_applicability(obj)
        audit(self.request.user,'study.created',obj,obj)
    @transaction.atomic
    def update(self,request,*args,**kwargs):
        obj=self.get_object(); require_study_access(request.user,obj,write=True)
        obj=Study.objects.select_for_update().get(pk=obj.pk); check_revision(request,obj)
        serializer=self.get_serializer(obj,data=request.data,partial=kwargs.get('partial',False)); serializer.is_valid(raise_exception=True)
        obj=serializer.save(); touch_study(obj,request.user,obj); obj.refresh_from_db()
        return Response(self.get_serializer(obj).data)
    def destroy(self,request,*args,**kwargs): raise ValidationError('Studies are retained; deleting provenance is not supported.')
    @action(detail=True,methods=['get'])
    def readiness(self,request,pk=None): return Response(readiness(self.get_object()))
    @action(detail=True,methods=['get','post'])
    @transaction.atomic
    def snapshot(self,request,pk=None):
        study=self.get_object()
        if request.method=='GET':
            from backend.apps.records.examinations import redact_snapshot
            return Response(redact_snapshot(snapshot_payload(study),request.user,study))
        require_study_access(request.user,study,write=True)
        snapshot=build_snapshot(study,request.user)
        from backend.apps.records.examinations import redact_snapshot
        return Response({'id':str(snapshot.pk),'revision':snapshot.revision,'content_hash':snapshot.content_hash,'payload':redact_snapshot(snapshot.payload,request.user,study)},status=201)
    @action(detail=True,methods=['get'])
    def snapshots(self,request,pk=None):
        return Response(list(self.get_object().snapshots.order_by('-created_at').values('id','revision','content_hash','approved','created_by','created_at')))
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def submit(self,request,pk=None):
        study=Study.objects.select_for_update().get(pk=self.get_object().pk)
        require_study_access(request.user,study,write=True); check_revision(request,study)
        if study.status=='in_review':return Response(self.get_serializer(study).data)
        study.status='in_review'; study.save(update_fields=['status','updated_at']); audit(request.user,'study.submitted',study,study)
        return Response(self.get_serializer(study).data)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def amend(self,request,pk=None):
        study=Study.objects.select_for_update().get(pk=self.get_object().pk)
        require_study_access(request.user,study,write=True); check_revision(request,study)
        touch_study(study,request.user,study,'study.amended'); study.refresh_from_db()
        return Response(self.get_serializer(study).data)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def approve(self,request,pk=None):
        study=Study.objects.select_for_update().select_related('framework').get(pk=self.get_object().pk)
        require_study_access(request.user,study,approve=True); check_revision(request,study)
        if study.status!='in_review': raise ValidationError('Submit the study for review before approval.')
        authored_content = (
            study.responses.filter(history__created_by=request.user).exists()
            or study.courses.filter(history__created_by=request.user).exists()
            or study.sections.filter(history__created_by=request.user).exists()
            or study.evidence.filter(created_by=request.user).exists()
            or AuditEvent.objects.filter(study=study, actor=request.user).filter(
                Q(action__in=('study.restored', 'study.metadata_imported'))
                | Q(object_type__in=('academics.academicdataset', 'academics.courserecord', 'selfstudy.studysection', 'evidence.evidence', 'evidence.evidenceversion', 'improvement.kpiobservation', 'improvement.improvementaction', 'improvement.surveysummary'), action__in=('created', 'updated', 'evidence.uploaded', 'evidence.version_uploaded'))
            ).exists()
        )
        if authored_content:
            raise ValidationError('A different reviewer must approve content they did not author.')
        report=readiness(study)
        if not report['ready']: raise ValidationError({'detail':'Study requirements are incomplete.','readiness':report})
        snapshot=build_snapshot(study,request.user,approved=True)
        ReviewDecision.objects.create(study=study,comment=str(request.data.get('comment','')),decision='approved',snapshot=snapshot,study_revision=study.revision,created_by=request.user)
        study.status='approved'; study.save(update_fields=['status','updated_at']);audit(request.user,'study.approved',study,study)
        return Response({'snapshot':str(snapshot.pk),'revision':study.revision,'content_hash':snapshot.content_hash,'status':'approved'})
    @action(detail=True,methods=['get'],url_path='academic-summary')
    def academic_summary(self,request,pk=None):
        from backend.apps.academics.datasets import academic_summary
        return Response(academic_summary(self.get_object()))
    @action(detail=True,methods=['get'])
    def backup(self,request,pk=None):
        study=self.get_object(); payload=snapshot_payload(study)
        from backend.apps.records.examinations import redact_snapshot
        payload=redact_snapshot(payload,request.user,study)
        return Response({'schema':'galala-study-metadata/v1','payload':payload,'warning':'Metadata only. Use the study-backup export to include evidence binaries.'})
    @action(detail=True,methods=['post'],url_path='import')
    @transaction.atomic
    def import_metadata(self,request,pk=None):
        study=Study.objects.select_for_update().select_related('framework').get(pk=self.get_object().pk)
        require_study_access(request.user,study,write=True); check_revision(request,study)
        payload=request.data.get('payload')
        if not isinstance(payload,dict): raise ValidationError('Provide backup payload object.')
        if payload.get('datasets'):
            raise ValidationError('Academic datasets and their versioned source references require a complete ZIP backup. Restore it through Publishing & backup.')
        if study.responses.exists() or study.sections.exists() or study.courses.exists(): raise ValidationError('Import requires an empty destination study.')
        if payload.get('framework')!=study.framework.catalog: raise ValidationError('Exact backup framework version does not match destination.')
        for key in ('responses','sections','courses','kpis','actions','surveys','applicability'):
            records=payload.get(key,[])
            if not isinstance(records,list) or len(records)>5000 or any(not isinstance(row,dict) for row in records): raise ValidationError(f'Invalid {key} records.')
        for data in payload.get('responses',[]):
            clean={k:data[k] for k in ('indicator_id','narrative','strengths','weaknesses','compliance','requirement_answers') if k in data}; clean['study']=str(study.pk)
            serializer=ResponseSerializer(data=clean,context={'request':request}); serializer.is_valid(raise_exception=True)
            obj=serializer.save(); NarrativeRevision.objects.create(response=obj,number=obj.revision,payload=json.loads(json.dumps(serializer.data,cls=DjangoJSONEncoder)),created_by=request.user)
        for data in payload.get('sections',[]):
            serializer=SectionSerializer(data={**{k:data[k] for k in ('key','title','content','order') if k in data},'study':str(study.pk)},context={'request':request})
            serializer.is_valid(raise_exception=True); obj=serializer.save()
            from backend.apps.selfstudy.models import SectionRevision
            SectionRevision.objects.create(section=obj,number=obj.revision,payload=json.loads(json.dumps(serializer.data,cls=DjangoJSONEncoder)),created_by=request.user)
        for data in payload.get('courses',[]):
            serializer=CourseSerializer(data={**{k:data[k] for k in ('course_code','source_scope_key','title','payload') if k in data},'study':str(study.pk)},context={'request':request,'restore_source_scope':True})
            serializer.is_valid(raise_exception=True); obj=serializer.save()
            CourseRevision.objects.create(course=obj,number=obj.revision,payload=obj.payload,created_by=request.user)
        for field,serializer_class,allowed in (
            ('kpis',KPISerializer,('code','title','unit','baseline','target','actual','denominator','numerator','definition','calculation','interpretation','source','period')),
            ('actions',ActionSerializer,('title','description','deadline','target','impact','resources')),
            ('surveys',SurveySerializer,('title','audience','period','invited','responses','findings','follow_up','instrument_version','limitations'))):
            for data in payload.get(field,[]):
                serializer=serializer_class(data={**{k:data[k] for k in allowed if k in data},'study':str(study.pk)},context={'request':request})
                serializer.is_valid(raise_exception=True); serializer.save()
        for data in payload.get('applicability',[]):
            obj=study.applicability.filter(indicator_id=data.get('indicator_id')).first()
            if obj is None: raise ValidationError('Unknown applicability indicator.')
            serializer=ApplicabilitySerializer(obj,data={k:data[k] for k in ('applicable','reason') if k in data},partial=True,context={'request':request})
            serializer.is_valid(raise_exception=True)
            # Preserve the profile/template baseline. Imported reviewer decisions
            # must be made again through the authorized applicability endpoint.
        touch_study(study,request.user,study,'study.metadata_imported'); study.refresh_from_db()
        return Response({'study':self.get_serializer(study).data,'evidence_restored':False,'warning':'Evidence binaries, links and approvals are not imported by this metadata endpoint.'})

class StudyBoundViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        qs=self.queryset
        shared=hasattr(qs.model,'workspace_id')
        condition=Q(study__in=accessible_studies(self.request.user))
        if shared: condition |= Q(workspace__in=accessible_workspaces(self.request.user))
        qs=qs.filter(condition)
        qs=filter_course_related_records(self.request.user,qs)
        if self.request.query_params.get('study'): qs=qs.filter(study_id=uuid_filter(self.request.query_params['study']))
        if self.request.query_params.get('workspace'):
            qs=qs.filter(workspace_id=uuid_filter(self.request.query_params['workspace'])) if shared else qs.none()
        if self.request.query_params.get('mine')=='true' and shared:
            owned=Q(assigned_to=self.request.user)|Q(created_by=self.request.user)
            if qs.model is CourseRecord:
                from backend.apps.records.models import RecordRevision
                authored=RecordRevision.objects.filter(resource='courses',created_by=self.request.user).values('record_id')
                approval=accessible_workspaces(self.request.user,approve=True)
                requested=Q(workspace__in=approval,stage_decisions__state='submitted')&~Q(pk__in=authored)&~Q(created_by=self.request.user)
                owned|=Q(workflow_task__reviewer=self.request.user)|(requested&(Q(workflow_task__reviewer__isnull=True)|Q(workflow_task__reviewer=self.request.user)))

            if any(field.name=='owner' and field.is_relation for field in qs.model._meta.fields):owned|=Q(owner=self.request.user)
            from backend.apps.records.models import StudyRecordLink
            qs=qs.filter(owned).exclude(pk__in=StudyRecordLink.objects.values('target_id')).distinct()
        elif self.request.query_params.get('mine')=='true' and qs.model is StudyAssignment:
            qs=qs.filter(user=self.request.user)
        return qs
    def assert_editable(self,obj):
        require_course_related_write(self.request.user,obj)
        if isinstance(obj,(IndicatorResponse,EvidenceLink,Applicability)):
            require_indicator_write(self.request.user,obj.study,obj.indicator_id)
        from backend.apps.records.models import StudyRecordLink
        if getattr(obj,'study_id',None) and StudyRecordLink.objects.filter(study_id=obj.study_id,target_id=obj.pk).exists():
            raise ValidationError('This is a pinned study record. Edit the original in Records, review it and explicitly update the study selection.')
    @transaction.atomic
    def perform_create(self,serializer):
        scope=serializer.validated_data.get('workspace') or serializer.validated_data['study']
        lock_scope(scope);require_record_scope(self.request.user,scope,write=True)
        extra={'created_by':self.request.user} if hasattr(self.queryset.model,'workspace_id') else {}
        if serializer.validated_data.get('workspace') and 'assigned_to' not in serializer.validated_data:extra['assigned_to']=self.request.user
        obj=serializer.save(**extra);self.record_revision(obj);capture_revision(obj,self.request.user)
        touch_scope(scope,self.request.user,obj,'created')
    @transaction.atomic
    def update(self,request,*args,**kwargs):
        obj=self.get_object();self.assert_editable(obj)
        scope=scope_of(obj) if hasattr(obj,'workspace_id') else obj.study
        lock_scope(scope);require_record_scope(request.user,scope,write=True)
        obj=self.queryset.select_for_update().get(pk=obj.pk)
        if hasattr(obj,'revision') and (getattr(obj,'workspace_id',None) or isinstance(obj,(IndicatorResponse,CourseRecord,AcademicDataset,StudySection)) or request.headers.get('If-Match')): check_revision(request,obj)
        serializer=self.get_serializer(obj,data=request.data,partial=kwargs.get('partial',False));serializer.is_valid(raise_exception=True)
        obj=serializer.save(**({'revision':obj.revision+1} if hasattr(obj,'revision') else {}))
        self.record_revision(obj);capture_revision(obj,request.user);touch_scope(scope,request.user,obj)
        return Response(self.get_serializer(obj).data)
    @transaction.atomic
    def perform_destroy(self,instance):
        self.assert_editable(instance)
        scope=scope_of(instance) if hasattr(instance,'workspace_id') else instance.study
        lock_scope(scope);require_record_scope(self.request.user,scope,write=True)
        if hasattr(instance,'workspace_id') or isinstance(instance,IndicatorResponse):
            raise ValidationError('Versioned content must be retained for audit.')
        touch_scope(scope,self.request.user,instance,'deleted');instance.delete()
    def record_revision(self,obj): pass

class SharedRecordActions:
    @extend_schema(request=None)
    @action(detail=True,methods=['post'],url_path='submit-record')
    @transaction.atomic
    def submit_record(self,request,pk=None):
        obj=self.get_object()
        if not getattr(obj,'workspace_id',None):raise ValidationError('Use the study review workflow for a study-owned record.')
        lock_scope(obj.workspace);require_record_scope(request.user,obj.workspace,write=True)
        require_course_related_write(request.user,obj)
        obj=self.queryset.select_for_update().get(pk=obj.pk);check_revision(request,obj)
        if obj.submitted_revision==obj.revision:return Response(self.get_serializer(obj).data)
        obj.submitted_revision=obj.revision;obj.save(update_fields=['submitted_revision','updated_at'])
        touch_scope(obj.workspace,request.user,obj,'record.submitted')
        return Response(self.get_serializer(obj).data)
    @extend_schema(request=inline_serializer(name='RecordReviewInput',fields={'comment':schema_serializers.CharField(required=False,allow_blank=True)}))
    @action(detail=True,methods=['post'],url_path='review-record')
    @transaction.atomic
    def review_record(self,request,pk=None):
        from backend.apps.records.revisions import approve_record
        obj=self.get_object()
        if not getattr(obj,'workspace_id',None): raise ValidationError('Use the study review workflow for a study-owned record.')
        lock_scope(obj.workspace);obj=self.queryset.select_for_update().get(pk=obj.pk);check_revision(request,obj)
        if isinstance(obj,AcademicDataset): return self.approve(request,pk)
        approve_record(obj,request.user,str(request.data.get('comment',''))[:5000])
        return Response(self.get_serializer(obj).data)

    @extend_schema(request=inline_serializer(name='RecordReturnInput',fields={'comment':schema_serializers.CharField()}))
    @action(detail=True,methods=['post'],url_path='return-record')
    @transaction.atomic
    def return_record(self,request,pk=None):
        from backend.apps.records.models import RecordRevision,RecordReview
        obj=self.get_object()
        if not getattr(obj,'workspace_id',None):raise ValidationError('Use the study review workflow for a study-owned record.')
        lock_scope(obj.workspace);require_record_scope(request.user,obj.workspace,approve=True)
        obj=self.queryset.select_for_update().get(pk=obj.pk);check_revision(request,obj)
        if obj.submitted_revision!=obj.revision or obj.approved_revision==obj.revision:raise ValidationError('Only a record awaiting review can be returned for changes.')
        versions=RecordRevision.objects.filter(resource=resource_for(obj),record_id=obj.pk)
        if obj.created_by_id==request.user.pk or versions.filter(created_by=request.user).exists():raise ValidationError('A different reviewer must review this record.')
        comment=request.data.get('comment','')
        if not isinstance(comment,str) or not comment.strip() or len(comment)>5000:raise ValidationError('Explain the changes required before returning this record.')
        RecordReview.objects.create(revision=versions.get(number=obj.revision),approved=False,comment=comment,created_by=request.user)
        obj.submitted_revision=None;obj.save(update_fields=['submitted_revision','updated_at'])
        touch_scope(obj.workspace,request.user,obj,'record.returned')
        return Response(self.get_serializer(obj).data)

class ApplicabilityViewSet(StudyBoundViewSet):
    queryset=Applicability.objects.all(); serializer_class=ApplicabilitySerializer
    http_method_names=['get','patch','head','options']
    def update(self,request,*args,**kwargs):
        require_study_access(request.user,self.get_object().study,approve=True)
        return super().update(request,*args,**kwargs)

class WaiverViewSet(StudyBoundViewSet):
    queryset=RequirementWaiver.objects.all()
    serializer_class=WaiverSerializer
    http_method_names=['get','post','head','options']
    @transaction.atomic
    def perform_create(self,serializer):
        study=Study.objects.select_for_update().get(pk=serializer.validated_data['study'].pk)
        require_study_access(self.request.user,study,approve=True)
        answer=study.responses.filter(indicator_id=serializer.validated_data['indicator_id']).first()
        if answer and answer.history.filter(created_by=self.request.user).exists():
            raise ValidationError('A different reviewer must decide non-applicability they did not author.')
        obj=serializer.save(created_by=self.request.user)
        touch_study(study,self.request.user,obj,'requirement.waiver_decided')

class ResponseViewSet(StudyBoundViewSet):
    queryset=IndicatorResponse.objects.all(); serializer_class=ResponseSerializer
    def record_revision(self,obj):
        NarrativeRevision.objects.create(response=obj,number=obj.revision,payload=json.loads(json.dumps(self.get_serializer(obj).data,cls=DjangoJSONEncoder)),created_by=self.request.user)
    @action(detail=True,methods=['get'])
    def history(self,request,pk=None):
        return Response(list(self.get_object().history.order_by('-number').values('id','number','payload','created_by','created_at')))

class EvidenceViewSet(SharedRecordActions,StudyBoundViewSet):
    queryset=Evidence.objects.prefetch_related('versions').all(); serializer_class=EvidenceSerializer
    def get_queryset(self):
        qs=super().get_queryset()
        from backend.apps.records.examinations import restricted_version_ids
        for scope in [*accessible_workspaces(self.request.user),*accessible_studies(self.request.user)]:
            denied=restricted_version_ids(self.request.user,scope)
            if denied:qs=qs.exclude(versions__pk__in=denied)
        from backend.apps.publishing.models import GeneratedEvidence
        from backend.apps.records.examinations import can_read_confidential,has_confidential_exams
        for registration in GeneratedEvidence.objects.filter(evidence_id__in=qs.values('pk')).select_related('job__workspace','job__study','job__snapshot','job__record_snapshot'):
            job=registration.job
            if not can_read_confidential(self.request.user,job.workspace or job.study) and has_confidential_exams(job.frozen_snapshot.payload):qs=qs.exclude(pk=registration.evidence_id)
        return qs.distinct()

    http_method_names=['get','post','patch','head','options']
    @transaction.atomic
    def perform_create(self,serializer):
        study=serializer.validated_data.get('workspace') or serializer.validated_data['study']; lock_scope(study)
        require_record_scope(self.request.user,study,write=True)
        upload=serializer.validated_data.pop('file')
        obj=serializer.save(created_by=self.request.user); create_version(obj,upload,self.request.user); obj.refresh_from_db()
        capture_revision(obj,self.request.user);touch_scope(study,self.request.user,obj,'evidence.uploaded')
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def versions(self,request,pk=None):
        asset=self.get_object();self.assert_editable(asset);lock_scope(scope_of(asset))
        require_record_scope(request.user,scope_of(asset),write=True)
        require_course_related_write(request.user,asset)
        if 'file' not in request.FILES: raise ValidationError({'file':'Required.'})
        version=create_version(asset,request.FILES['file'],request.user)
        asset.refresh_from_db();asset.revision+=1;asset.save(update_fields=['revision','updated_at']);capture_revision(asset,request.user);touch_scope(scope_of(asset),request.user,version,'evidence.version_uploaded')
        return Response(EvidenceVersionSerializer(version).data,status=201)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def rescan(self,request,pk=None):
        asset=self.get_object();self.assert_editable(asset);lock_scope(scope_of(asset))
        require_record_scope(request.user,scope_of(asset),write=True)
        require_course_related_write(request.user,asset)
        version=asset.versions.filter(pk=request.data.get('version')).first() if request.data.get('version') else asset.current_version
        if not version: raise NotFound('Version unavailable.')
        if version.scan_status=='accepted': raise ValidationError('Accepted immutable versions do not need rescan; upload a new version.')
        version.scan_status='pending'; version.scan_attempts=0; version.next_scan_at=None; version.scan_detail='Queued for scanning.'
        version.save(update_fields=['scan_status','scan_attempts','next_scan_at','scan_detail','updated_at'])
        from backend.apps.evidence.tasks import dispatch_scan
        transaction.on_commit(lambda:dispatch_scan(str(version.pk)))
        touch_scope(scope_of(asset),request.user,version,'evidence.scan_requested')
        return Response(EvidenceVersionSerializer(version).data)
    @action(detail=True,methods=['get'])
    def download(self,request,pk=None):
        asset=self.get_object()
        version=asset.versions.filter(pk=uuid_filter(request.query_params['version'])).first() if request.query_params.get('version') else asset.current_version
        if not version or version.scan_status!='accepted': raise NotFound('Accepted evidence is unavailable.')
        from backend.apps.records.examinations import can_access
        from backend.apps.records.models import CourseExamination
        if asset.workspace_id:
            for exam in CourseExamination.objects.filter(course__workspace=asset.workspace,archived=False).select_related('course__workspace'):
                if any(str(ref.get('version_id'))==str(version.pk) for ref in exam.payload.get('evidence',[])) and not can_access(request.user,exam):
                    raise NotFound('Accepted evidence is unavailable.')
        try: stream=version.file.open('rb')
        except (OSError,ValueError): raise NotFound('Evidence file is missing.')
        digest=hashlib.sha256()
        for chunk in iter(lambda:stream.read(65536),b''): digest.update(chunk)
        if digest.hexdigest()!=version.sha256:
            stream.close(); raise Conflict('Evidence integrity validation failed. Restore the original version.')
        stream.seek(0)
        audit(request.user,'evidence.downloaded',version,asset.study)
        response=FileResponse(stream,as_attachment=True,filename=version.original_name,content_type='application/octet-stream')
        response['X-Content-Type-Options']='nosniff'; response['Cache-Control']='private, no-store'; return response

class EvidenceLinkViewSet(StudyBoundViewSet):
    queryset=EvidenceLink.objects.all(); serializer_class=EvidenceLinkSerializer

from backend.apps.records.course_api import CourseWorkflowActions

class CourseViewSet(CourseWorkflowActions,SharedRecordActions,StudyBoundViewSet):
    queryset=CourseRecord.objects.all(); serializer_class=CourseSerializer
    def get_queryset(self):
        qs=super().get_queryset()
        if self.action=='list':
            filters={'academic_year':'workspace__academic_year','program':'workspace__program_id','assignee':'assigned_to_id'}
            for param,field in filters.items():
                value=self.request.query_params.get(param)
                if value:qs=qs.filter(**{field:uuid_filter(value) if param in ('program','assignee') else value})
            if self.request.query_params.get('overdue')=='true':
                from django.utils import timezone
                qs=qs.filter(workflow_task__due_at__lt=timezone.now())
            stage=self.request.query_params.get('stage')
            if stage:
                from backend.apps.records.course_workflow import stage_state,STAGES
                parts=stage.split(':')
                if len(parts)!=2 or parts[0] not in STAGES or parts[1] not in ('draft','submitted','returned','approved'):raise ValidationError('Filter stage as specification:submitted or complete_file:approved.')
                ids=[course.pk for course in qs if stage_state(course,parts[0])['state']==parts[1]]
                qs=qs.filter(pk__in=ids)
        from django.db.models import Prefetch
        from backend.apps.records.models import CourseStageDecision,CourseExamination
        return qs.select_related('workspace__faculty','workspace__program','study__faculty','study__program','assigned_to','workflow_task__reviewer').prefetch_related(Prefetch('stage_decisions',queryset=CourseStageDecision.objects.only('id','course_id','stage','state','course_revision','content_hash','comment','created_at')),Prefetch('examinations',queryset=CourseExamination.objects.only('id','course_id','external_id','revision','payload','approved_revision','archived')))

    def record_revision(self,obj):
        from backend.apps.records.examinations import sync_examinations
        sync_examinations(obj,self.request.user)
        if obj.workspace_id:
            from backend.apps.records.models import CourseDefinition
            obj.definition,_=CourseDefinition.objects.get_or_create(faculty_id=obj.workspace.faculty_id,code=obj.course_code,defaults={'title':obj.title})
            obj.save(update_fields=['definition','updated_at'])
        CourseRevision.objects.create(course=obj,number=obj.revision,payload=obj.payload,created_by=self.request.user)
    @action(detail=True,methods=['get'])
    def history(self,request,pk=None):
        course=self.get_object()
        from backend.apps.records.examinations import redact_course_payload
        rows=list(course.history.order_by('-number').values('id','number','payload','created_by','created_at'))
        for row in rows:row['payload']=redact_course_payload(course,request.user,row['payload'])
        return Response(rows)

class SectionViewSet(StudyBoundViewSet):
    queryset=StudySection.objects.all()
    serializer_class=SectionSerializer
    def record_revision(self,obj):
        from backend.apps.selfstudy.models import SectionRevision
        SectionRevision.objects.create(section=obj,number=obj.revision,payload=json.loads(json.dumps(self.get_serializer(obj).data,cls=DjangoJSONEncoder)),created_by=self.request.user)
    @action(detail=True,methods=['get'])
    def history(self,request,pk=None):
        return Response(list(self.get_object().history.order_by('-number').values('id','number','payload','created_by','created_at')))
class KPIViewSet(SharedRecordActions,StudyBoundViewSet): queryset=KPIObservation.objects.all(); serializer_class=KPISerializer
class ActionViewSet(SharedRecordActions,StudyBoundViewSet):
    queryset=ImprovementAction.objects.all(); serializer_class=ActionSerializer
    def record_revision(self,obj):
        if obj.impact_reviewed_by_id:
            obj.impact_reviewed_by=None
            if obj.status=='impact_verified': obj.status='completed'
            obj.save(update_fields=['impact_reviewed_by','status','updated_at'])
    @action(detail=True,methods=['post'],url_path='verify-impact')
    @transaction.atomic
    def verify_impact(self,request,pk=None):
        obj=self.get_object();self.assert_editable(obj)
        lock_scope(scope_of(obj))
        obj=ImprovementAction.objects.select_for_update().get(pk=obj.pk)
        require_record_scope(request.user,scope_of(obj),approve=True)
        if obj.workspace_id:check_revision(request,obj)
        if obj.status!='completed' or not obj.impact.strip() or not obj.impact_evidence:
            raise ValidationError('Complete the action, describe its measured impact and cite source evidence first.')
        if obj.owner_id==request.user.pk or AuditEvent.objects.filter(object_id=str(obj.pk),actor=request.user,action__in=('created','updated')).exists():
            raise ValidationError('A different reviewer must verify this action’s impact.')
        from types import SimpleNamespace
        from backend.apps.academics.datasets import validate_dataset_sources
        validate_dataset_sources(SimpleNamespace(study=obj.study,workspace=obj.workspace,workspace_id=obj.workspace_id,payload={'evidence_versions':obj.impact_evidence}))
        obj.status='impact_verified'; obj.impact_reviewed_by=request.user
        obj.save(update_fields=['status','impact_reviewed_by','updated_at'])
        if obj.workspace_id:
            obj.revision+=1;obj.save(update_fields=['revision','updated_at']);capture_revision(obj,request.user)
        touch_scope(scope_of(obj),request.user,obj,'action.impact_verified')
        return Response(self.get_serializer(obj).data)
class SurveyViewSet(SharedRecordActions,StudyBoundViewSet): queryset=SurveySummary.objects.all(); serializer_class=SurveySerializer

class ReviewViewSet(StudyBoundViewSet):
    queryset=ReviewDecision.objects.all(); serializer_class=ReviewSerializer
    http_method_names=['get','post','head','options']
    @transaction.atomic
    def perform_create(self,serializer):
        study=Study.objects.select_for_update().get(pk=serializer.validated_data['study'].pk)
        require_study_access(self.request.user,study,approve=True)
        obj=serializer.save(created_by=self.request.user,study_revision=study.revision)
        if obj.decision=='changes_requested':
            study.status='draft'; study.save(update_fields=['status','updated_at'])
        audit(self.request.user,'review.created',obj,study)

class AuditViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=AuditSerializer
    def get_queryset(self):
        qs=AuditEvent.objects.all() if self.request.user.is_staff else AuditEvent.objects.filter(study__in=accessible_studies(self.request.user))
        if self.request.query_params.get('study'): qs=qs.filter(study_id=uuid_filter(self.request.query_params['study']))
        return qs.order_by('-created_at')

class LegacyFrameworkView(APIView):
    def get(self,request,framework_type):
        framework=FrameworkVersion.objects.filter(type=framework_type).order_by('-created_at').first()
        if framework: return Response(framework.catalog)
        raise NotFound('Framework has not been imported. Run seed_platform.')

class CatalogView(APIView):
    def get(self,request):
        path=settings.BASE_DIR/'frontend/public/catalogs.json'
        if not path.exists(): raise NotFound('Catalog asset unavailable.')
        return Response(json.loads(path.read_text(encoding='utf-8')))

class AssignmentViewSet(StudyBoundViewSet):
    queryset=StudyAssignment.objects.all(); serializer_class=AssignmentSerializer
    @transaction.atomic
    def perform_create(self,serializer):
        study=serializer.validated_data['study']; require_assignment_manage(self.request.user,study)
        super().perform_create(serializer)
    def update(self,request,*args,**kwargs):
        require_assignment_manage(request.user,self.get_object().study)
        return super().update(request,*args,**kwargs)
    def perform_destroy(self,instance):
        require_assignment_manage(self.request.user,instance.study)
        return super().perform_destroy(instance)

class DatasetViewSet(SharedRecordActions,StudyBoundViewSet):
    queryset = AcademicDataset.objects.all()
    serializer_class = DatasetSerializer
    http_method_names = ['get','post','patch','head','options']
    @transaction.atomic
    def perform_create(self, serializer):
        study = serializer.validated_data.get('workspace') or serializer.validated_data['study']
        lock_scope(study)
        require_record_scope(self.request.user, study, write=True)
        obj = serializer.save(created_by=self.request.user)
        self.record_revision(obj)
        capture_revision(obj,self.request.user);touch_scope(study,self.request.user,obj,'created')
    def record_revision(self, obj):
        from backend.apps.academics.models import DatasetRevision
        if obj.approved_revision is not None:
            obj.approved_revision = None; obj.approved_by = None
            obj.save(update_fields=['approved_revision','approved_by','updated_at'])
        DatasetRevision.objects.create(dataset=obj,number=obj.revision,payload=json.loads(json.dumps(self.get_serializer(obj).data,cls=DjangoJSONEncoder)),created_by=self.request.user)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def approve(self, request, pk=None):
        from backend.apps.academics.datasets import validate_dataset
        obj = self.get_object();self.assert_editable(obj)
        lock_scope(scope_of(obj))
        obj = AcademicDataset.objects.select_for_update().get(pk=obj.pk)
        require_record_scope(request.user,scope_of(obj),approve=True)
        check_revision(request,obj)
        if obj.workspace_id and obj.submitted_revision!=obj.revision:raise ValidationError('Submit the current record revision for review first.')
        if obj.created_by_id == request.user.pk or obj.history.filter(created_by=request.user).exists():
            raise ValidationError('A different reviewer must approve this dataset.')
        validate_dataset(obj.kind,obj.payload,scope_of(obj),obj)
        if obj.kind == 'curriculum_mapping':
            specs = scope_of(obj).datasets.filter(kind='program_specification',approved_revision__isnull=False)
            plos = {x['code'] for spec in specs if spec.approved_revision == spec.revision for x in spec.payload['plos']}
            if obj.payload['plo_code'] not in plos: raise ValidationError('Approve a program specification containing this PLO first.')
        ids = obj.payload.get('evidence_versions',[])
        if obj.kind in ('students','staff','resources','attainment','program_specification','course_catalog','course_policy') and not ids:
            raise ValidationError('Measured datasets require an accepted source evidence version before approval.')
        from backend.apps.academics.datasets import validate_dataset_sources
        validate_dataset_sources(obj)
        obj.approved_revision = obj.revision; obj.approved_by = request.user
        obj.save(update_fields=['approved_revision','approved_by','updated_at'])
        
        if obj.workspace_id:
            from backend.apps.records.models import RecordRevision,RecordReview
            version=RecordRevision.objects.get(resource='datasets',record_id=obj.pk,number=obj.revision)
            RecordReview.objects.create(revision=version,approved=True,created_by=request.user)
        touch_scope(scope_of(obj),request.user,obj,'dataset.approved')
        return Response(self.get_serializer(obj).data)
    @action(detail=True,methods=['get'])
    def history(self,request,pk=None):
        return Response(list(self.get_object().history.order_by('-number').values('id','number','payload','created_by','created_at')))
