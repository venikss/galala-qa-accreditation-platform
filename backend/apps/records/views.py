from drf_spectacular.utils import extend_schema,extend_schema_view,OpenApiTypes
from .serializers import RecordSelectionSerializer,LegacyImportSerializer
from django.db import transaction
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from backend.api.permissions import accessible_workspaces,require_study_access,require_workspace_access
from backend.apps.records.models import RecordWorkspace,RecordRevision,StudyRecordLink
from backend.apps.records.serializers import WorkspaceSerializer
from backend.apps.records.linking import select_record,reviewed_revision
from backend.apps.records.revisions import resources,record_payload,capture_revision
from backend.apps.studies.models import Study
from backend.api.views import uuid_filter,check_revision
from .collection import CollectionPlanInput
from rest_framework import serializers

class PlanConfirmationInput(serializers.Serializer):
    comment=serializers.CharField(max_length=5000)

class WorkspaceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=WorkspaceSerializer
    def get_queryset(self):return accessible_workspaces(self.request.user).order_by('-academic_year','semester').select_related('faculty','program')
    @extend_schema(request=WorkspaceSerializer,responses=WorkspaceSerializer)
    @action(detail=False,methods=['post'])
    @transaction.atomic
    def resolve(self,request):
        # Idempotent scope selection; not an accreditation-project creation step.
        class Input(WorkspaceSerializer):
            class Meta(WorkspaceSerializer.Meta):validators=[]
        serializer=Input(data=request.data,context={'request':request});serializer.is_valid(raise_exception=True)
        from .course_workflow import normalize_period
        values=serializer.validated_data
        matches=[workspace for workspace in RecordWorkspace.objects.filter(faculty=values['faculty'],program=values['program'],semester=values['semester']) if normalize_period(workspace.academic_year)==values['academic_year']]
        if len(matches)>1:raise ValidationError('Equivalent reporting periods require reconciliation by an administrator before creating another offering.')
        if matches:obj,created=matches[0],False
        else:obj,created=RecordWorkspace.objects.get_or_create(**values,defaults={'created_by':request.user})
        return Response(self.get_serializer(obj).data,status=201 if created else 200)
    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get'],url_path='course-sources')
    def course_sources(self,request,pk=None):
        from .course_workflow import source_options
        return Response(source_options(self.get_object(),request.user))
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get','post'],url_path='document-preview')
    def document_preview(self,request,pk=None):
        from .document_intake import create_preview,intake_payload
        from .models import DocumentIntake
        workspace=self.get_object();require_workspace_access(request.user,workspace,write=True)
        if request.method=='GET':
            from django.shortcuts import get_object_or_404
            item=get_object_or_404(DocumentIntake,pk=uuid_filter(request.query_params.get('preview_id')),workspace=workspace,created_by=request.user)
        else:
            class Input(serializers.Serializer):
                evidence_version=serializers.UUIDField()
                kind=serializers.ChoiceField(choices=['program_specification','course_catalog','course_specification','schedule','grades'])
            data=Input(data=request.data);data.is_valid(raise_exception=True)
            item=create_preview(workspace,request.user,data.validated_data['evidence_version'],data.validated_data['kind'])
        return Response(intake_payload(item),status=201 if request.method=='POST' else 200)
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='document-commit')
    def document_commit(self,request,pk=None):
        from .document_intake import commit_preview
        class Input(serializers.Serializer):preview_id=serializers.UUIDField()
        data=Input(data=request.data);data.is_valid(raise_exception=True)
        receipt=commit_preview(self.get_object(),request.user,data.validated_data['preview_id'],request)
        return Response({'receipt':str(receipt.pk),'record_ids':receipt.record_ids,'confirmed_hash':receipt.confirmed_hash,'review_required':True},status=201)
    @extend_schema(request=LegacyImportSerializer,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='import-study-record')
    @transaction.atomic
    def import_study_record(self,request,pk=None):
        from .migration import import_study_record
        from rest_framework import serializers
        class Input(serializers.Serializer):
            resource=serializers.ChoiceField(choices=list(resources()))
            record_id=serializers.UUIDField()
        serializer=Input(data=request.data);serializer.is_valid(raise_exception=True)
        item=import_study_record(self.get_object(),serializer.validated_data['resource'],serializer.validated_data['record_id'],request.user)
        return Response({'id':str(item.pk),'record_id':str(item.target_id),'original_preserved':True,'review_required':True},status=201)
    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['get'],url_path='academic-summary')
    def academic_summary(self,request,pk=None):
        from backend.apps.academics.datasets import academic_summary
        return Response(academic_summary(self.get_object()))
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='import-preview')
    def import_preview(self,request,pk=None):
        from .intake import read_rows,preview_import
        return Response(preview_import(self.get_object(),read_rows(request),request))
    @extend_schema(request=OpenApiTypes.OBJECT,responses=OpenApiTypes.OBJECT)
    @action(detail=True,methods=['post'],url_path='import-commit')
    def import_commit(self,request,pk=None):
        from .intake import commit_import
        class Input(serializers.Serializer):preview_id=serializers.UUIDField()
        data=Input(data=request.data);data.is_valid(raise_exception=True)
        item=commit_import(self.get_object(),data.validated_data['preview_id'],request)
        return Response({'receipt':str(item.pk),'record_ids':item.record_ids,'review_required':True},status=201)

@extend_schema_view(list=extend_schema(operation_id='study_record_selections',responses=OpenApiTypes.OBJECT),create=extend_schema(request=RecordSelectionSerializer,responses=OpenApiTypes.OBJECT))
class StudyRecordsViewSet(viewsets.ViewSet):
    serializer_class=RecordSelectionSerializer
    def study(self,request,pk,write=False):
        from django.shortcuts import get_object_or_404
        from backend.api.permissions import accessible_studies
        return get_object_or_404(accessible_studies(request.user,write=write),pk=uuid_filter(pk))
    def list(self,request,study_pk=None):
        study=self.study(request,study_pk)
        rows=[]
        for link in study.record_links.filter(active=True).select_related('source').order_by('created_at'):
            version=link.source;model=resources()[version.resource];origin=model.objects.filter(pk=version.record_id).first()
            from .access import filter_course_related_records
            if not filter_course_related_records(request.user,model.objects.filter(pk=link.target_id)).exists():continue
            rows.append({'id':str(link.pk),'resource':version.resource,'record_id':str(version.record_id),'revision':version.number,'target_id':str(link.target_id),'title':version.payload.get('title',''),'source_workspace':version.payload.get('workspace'),'latest_revision':origin.revision if origin else version.number,'latest_reviewed_revision':RecordRevision.objects.filter(resource=version.resource,record_id=version.record_id,reviews__approved=True).order_by('-number').values_list('number',flat=True).first(),'reviewed':version.reviews.filter(approved=True).exists()})
        from backend.apps.academics.models import CourseRecord
        for row in rows:
            if row['resource']=='courses':
                target=CourseRecord.all_objects.filter(pk=row['target_id']).first()
                provenance=target.payload.get('_workflow_provenance',{}) if target else {}
                from .models import CourseStageDecision
                row['latest_complete_file_revision']=CourseStageDecision.objects.filter(course_id=row['record_id'],stage='complete_file',state='approved').order_by('-course_revision').values_list('course_revision',flat=True).first()
                row['course_stage']=provenance.get('stage','specification')
                row['legacy_scope_warning']=provenance.get('legacy_scope_warning',not bool(provenance.get('decision_id')))
        return Response(rows)
    @transaction.atomic
    def create(self,request,study_pk=None):
        visible=self.study(request,study_pk,write=True)
        study=Study.objects.select_for_update().get(pk=visible.pk)
        check_revision(request,study)
        from rest_framework import serializers
        class Input(serializers.Serializer):
            resource=serializers.ChoiceField(choices=list(resources()))
            record_id=serializers.UUIDField()
            revision=serializers.IntegerField(min_value=1,required=False)
            replace=serializers.BooleanField(default=False)
            course_stage=serializers.ChoiceField(choices=['specification','complete_file'],default='specification')
        data=Input(data=request.data);data.is_valid(raise_exception=True);values=data.validated_data
        source=reviewed_revision(values['resource'],values['record_id'],values.get('revision'))
        link=select_record(study,source,request.user,replace=values['replace'],course_stage=values['course_stage'])
        return Response({'id':str(link.pk),'target_id':str(link.target_id),'revision':source.number},status=201)

class StudySetupViewSet(viewsets.ReadOnlyModelViewSet):
    from .serializers import StudySetupSerializer
    serializer_class=StudySetupSerializer
    from .models import StudySetupPolicy
    queryset=StudySetupPolicy.objects.filter(enabled=True)

@extend_schema_view(retrieve=extend_schema(responses=OpenApiTypes.OBJECT),update=extend_schema(request=CollectionPlanInput,responses=OpenApiTypes.OBJECT))
class CollectionPlanViewSet(viewsets.ViewSet):
    from .collection import CollectionPlanInput
    serializer_class=CollectionPlanInput
    def get_study(self,request,study_pk):
        from django.shortcuts import get_object_or_404
        from backend.api.permissions import accessible_studies
        visible=get_object_or_404(accessible_studies(request.user),pk=study_pk)
        return Study.objects.select_for_update().get(pk=visible.pk) if request.method!='GET' else visible
    def retrieve(self,request,study_pk=None):
        from .collection import plan_payload
        return Response(plan_payload(self.get_study(request,study_pk)))
    @transaction.atomic
    def update(self,request,study_pk=None):
        from .collection import CollectionPlanInput,latest_plan,plan_payload
        from .models import StudyCollectionPlan
        from backend.apps.studies.services import touch_study
        study=self.get_study(request,study_pk);require_study_access(request.user,study,write=True);check_revision(request,study)
        data=CollectionPlanInput(data=request.data,context={'study':study});data.is_valid(raise_exception=True)
        previous=latest_plan(study)
        plan=StudyCollectionPlan.objects.create(study=study,number=previous.number+1 if previous else 1,created_by=request.user,**data.validated_data)
        study.collection_plan_required=True;study.save(update_fields=['collection_plan_required'])
        touch_study(study,request.user,plan,'collection_plan.changed')
        return Response(plan_payload(study,plan))
    @extend_schema(request=PlanConfirmationInput,responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def confirm(self,request,study_pk=None):
        from .collection import latest_plan,plan_payload
        from .models import CollectionPlanConfirmation
        from backend.apps.studies.services import touch_study
        study=self.get_study(request,study_pk);require_study_access(request.user,study,approve=True);check_revision(request,study)
        plan=latest_plan(study)
        if not plan:raise ValidationError('Configure the collection requirements before confirmation.')
        if study.collection_plans.filter(created_by=request.user).exists():raise ValidationError('A different reviewer must confirm the collection plan.')
        comment=request.data.get('comment','')
        if not isinstance(comment,str) or not comment.strip() or len(comment)>5000:raise ValidationError('Explain the academic basis for confirming these requirements.')
        if not hasattr(plan,'confirmation'):
            obj=CollectionPlanConfirmation.objects.create(plan=plan,comment=comment.strip(),created_by=request.user)
            touch_study(study,request.user,obj,'collection_plan.confirmed')
        return Response(plan_payload(study,plan))

@extend_schema_view(destroy=extend_schema(responses={204:None}),retrieve=extend_schema(responses=OpenApiTypes.OBJECT))
class SelectionDetailViewSet(viewsets.ViewSet):
    serializer_class=RecordSelectionSerializer
    def link(self,request,study_pk,pk,write=False):
        from django.shortcuts import get_object_or_404
        from backend.api.permissions import accessible_studies
        study=get_object_or_404(accessible_studies(request.user,write=write),pk=study_pk)
        if write:study=Study.objects.select_for_update().get(pk=study.pk)
        link=get_object_or_404(study.record_links.select_related('source'),pk=pk,active=True)
        from .access import filter_course_related_records,require_course_related_write
        model=resources()[link.source.resource]
        target=get_object_or_404(filter_course_related_records(request.user,model.objects.all()),pk=link.target_id)
        if write:require_course_related_write(request.user,target)
        return study,link
    @transaction.atomic
    def destroy(self,request,study_pk=None,pk=None):
        from .selections import unselect_record
        study,link=self.link(request,study_pk,pk,write=True);check_revision(request,study)
        unselect_record(study,link,request.user)
        return Response(status=204)
    def retrieve(self,request,study_pk=None,pk=None):
        from .selections import compare_payloads
        study,link=self.link(request,study_pk,pk)
        number=request.query_params.get('revision')
        try:number=int(number) if number else None
        except ValueError:raise ValidationError('Choose a valid source revision.')
        if link.source.resource=='courses':
            from backend.apps.academics.models import CourseRecord
            from .models import CourseStageDecision
            target=CourseRecord.all_objects.filter(pk=link.target_id).first()
            stage=target.payload.get('_workflow_provenance',{}).get('stage','specification') if target else 'specification'
            if stage=='complete_file':
                decisions=CourseStageDecision.objects.filter(course_id=link.source.record_id,stage='complete_file',state='approved')
                if number is not None:decisions=decisions.filter(course_revision=number)
                number=decisions.order_by('-course_revision').values_list('course_revision',flat=True).first()
                if number is None:raise ValidationError('No approved complete-file revision is available for comparison.')
        proposed=reviewed_revision(link.source.resource,link.source.record_id,number)
        model=resources()[link.source.resource]
        origin=model.objects.select_related('workspace').get(pk=link.source.record_id)
        require_workspace_access(request.user,origin.workspace)
        from .access import filter_course_related_records
        if not filter_course_related_records(request.user,model.objects.filter(pk=origin.pk)).exists():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Access to the selected course and its source is required.')
        return Response({'selected_revision':link.source.number,'proposed_revision':proposed.number,'changes':compare_payloads(link.source.payload,proposed.payload),'limit':200})
