from backend.apps.records.scopes import owner_filter, scope_of
from backend.api.permissions import accessible_workspaces, require_record_scope
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from backend.apps.organizations.models import Faculty, Program, Membership
from backend.apps.frameworks.models import FrameworkVersion, TemplateVersion
from backend.apps.studies.models import Study, Applicability, IndicatorResponse
from backend.apps.evidence.models import Evidence, EvidenceVersion, EvidenceLink
from backend.apps.academics.models import CourseRecord
from backend.apps.selfstudy.models import StudySection
from backend.apps.reviews.models import ReviewDecision
from backend.apps.improvement.models import KPIObservation, ImprovementAction, SurveySummary
from backend.apps.audit.models import AuditEvent
from backend.api.permissions import accessible_studies, require_scope
from backend.apps.studies.services import indicator_map

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, trim_whitespace=False)
    class Meta:
        model = get_user_model()
        fields = ['id','username','first_name','last_name','email','password','is_active','is_staff','is_superuser']
        read_only_fields = ['id','is_staff','is_superuser']
    def validate_email(self,value):
        value=value.strip().lower()
        existing=get_user_model().objects.filter(email__iexact=value).exclude(pk=self.instance.pk if self.instance else None)
        if value and existing.exists():raise serializers.ValidationError('This email address is already assigned to another account.')
        return value
    def validate_password(self, value):
        if len(value)>1000:raise serializers.ValidationError('The password is too long.')
        try: validate_password(value)
        except DjangoValidationError as exc: raise serializers.ValidationError(exc.messages)
        return value
    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)
    def update(self, instance, validated_data):
        password=validated_data.pop('password',None)
        for key,value in validated_data.items(): setattr(instance,key,value)
        if password: instance.set_password(password)
        instance.save(); return instance

class PublicUserSerializer(serializers.ModelSerializer):
    class Meta:
        model=get_user_model();fields=['id','username','first_name','last_name'];read_only_fields=fields

class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model=Faculty; fields='__all__'; read_only_fields=['id','created_at','updated_at']

class ProgramSerializer(serializers.ModelSerializer):
    def validate_faculty(self,value):
        if self.instance and self.instance.faculty_id!=value.pk:raise serializers.ValidationError('Program faculty cannot be changed. Create a new program instead.')
        return value
    class Meta:
        model=Program; fields='__all__'; read_only_fields=['id','created_at','updated_at']

class MembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model=Membership; fields='__all__'; read_only_fields=['id','created_at','updated_at']
    def validate(self, attrs):
        faculty=attrs.get('faculty', getattr(self.instance,'faculty',None))
        program=attrs.get('program', getattr(self.instance,'program',None))
        role=attrs.get('role', getattr(self.instance,'role',None))
        if program and program.faculty_id != faculty.pk: raise serializers.ValidationError('Program must belong to faculty.')
        if role=='faculty_admin' and program: raise serializers.ValidationError('Faculty admin requires faculty-wide membership.')
        if role=='program_admin' and not program: raise serializers.ValidationError('Program admin requires a program.')
        return attrs

class FrameworkSerializer(serializers.ModelSerializer):
    class Meta: model=FrameworkVersion; fields='__all__'

class TemplateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='display_name', read_only=True)
    class Meta: model=TemplateVersion; fields='__all__'

class StudySerializer(serializers.ModelSerializer):
    permissions=serializers.SerializerMethodField()
    class Meta:
        model=Study; fields='__all__'
        read_only_fields=['id','created_at','updated_at','created_by','status','revision','collection_plan_required']
    def get_permissions(self,obj) -> dict:
        user=self.context['request'].user
        from backend.apps.studies.access import editable_standard_ids,can_manage_standard_assignments
        return {'write':accessible_studies(user,write=True).filter(pk=obj.pk).exists(),
                'approve':accessible_studies(user,approve=True).filter(pk=obj.pk).exists(),
                'editable_standard_ids':editable_standard_ids(user,obj),
                'manage_assignments':can_manage_standard_assignments(user,obj)}
    def validate(self,attrs):
        faculty=attrs.get('faculty',getattr(self.instance,'faculty',None))
        program=attrs.get('program',getattr(self.instance,'program',None))
        framework=attrs.get('framework',getattr(self.instance,'framework',None))
        profile=attrs.get('profile',getattr(self.instance,'profile','full'))
        require_scope(self.context['request'].user,faculty,program,write=True)
        if program and program.faculty_id!=faculty.pk: raise serializers.ValidationError('Program must belong to faculty.')
        if framework.type=='program' and not program: raise serializers.ValidationError('Program accreditation requires a program.')
        if framework.type=='institutional' and program: raise serializers.ValidationError('Institutional study must target a faculty.')
        if profile=='faculty_without_postgraduate' and framework.type!='institutional': raise serializers.ValidationError('Faculty profile requires institutional framework.')
        if not self.instance or 'template' in attrs:
            template=attrs.get('template')
            if template and (framework.type!='institutional' or template.key!='faculty-self-study'):
                raise serializers.ValidationError('Select a compatible self-study template.')
        if self.instance and any(key in attrs and attrs[key]!=getattr(self.instance,key) for key in ('faculty','program','framework','profile')):
            raise serializers.ValidationError('Study scope and framework are immutable. Create another study.')
        return attrs

class StudyBoundSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    source_record = serializers.SerializerMethodField()
    review_state = serializers.SerializerMethodField()
    review_feedback = serializers.SerializerMethodField()
    reviewed_source = serializers.SerializerMethodField()
    def get_reviewed_source(self,obj) -> dict | None:
        if not getattr(obj,'workspace_id',None):return None
        from backend.apps.records.models import RecordRevision
        from backend.apps.records.revisions import resource_for
        version=RecordRevision.objects.filter(resource=resource_for(obj),record_id=obj.pk,reviews__approved=True).order_by('-number').first()
        return {'revision':version.number,'title':version.payload.get('title','')} if version else None
    def get_fields(self):
        fields=super().get_fields()
        if 'source_scope_key' in fields:
            fields['source_scope_key'].read_only=not self.context.get('restore_source_scope',False)
        if 'archived' in fields:fields['archived'].read_only=True
        return fields
    def get_review_feedback(self,obj) -> str:
        if not getattr(obj,'workspace_id',None):return ''
        from backend.apps.records.models import RecordReview
        from backend.apps.records.revisions import resource_for
        review=RecordReview.objects.filter(revision__resource=resource_for(obj),revision__record_id=obj.pk,revision__number=obj.revision).order_by('-created_at').first()
        return review.comment if review else '' 
    def get_review_state(self,obj) -> str:
        if getattr(obj,'approved_revision',None)==getattr(obj,'revision',-1):return 'reviewed'
        if getattr(obj,'submitted_revision',None)==getattr(obj,'revision',-1):return 'in_review'
        return 'draft'
    def get_permissions(self,obj) -> dict:
        scope=scope_of(obj) if hasattr(obj,'workspace_id') else obj.study
        from backend.apps.records.models import RecordWorkspace
        access=accessible_workspaces if isinstance(scope,RecordWorkspace) else accessible_studies
        user=self.context['request'].user
        independent=True
        if getattr(obj,'workspace_id',None):
            from backend.apps.records.models import RecordRevision
            from backend.apps.records.revisions import resource_for
            independent=obj.created_by_id!=user.pk and not RecordRevision.objects.filter(resource=resource_for(obj),record_id=obj.pk,created_by=user).exists()
        write=access(user,write=True).filter(pk=scope.pk).exists()
        if isinstance(obj,CourseRecord):
            from backend.api.permissions import can_access_course
            write=write and can_access_course(user,obj,write=True)
        if write and isinstance(obj,(Evidence,AcademicDataset)):
            from backend.apps.records.access import require_course_related_write
            from rest_framework.exceptions import PermissionDenied
            try:require_course_related_write(user,obj)
            except PermissionDenied:write=False
        if isinstance(obj,(IndicatorResponse,EvidenceLink,Applicability)):
            from backend.apps.studies.access import can_edit_indicator
            write=write and can_edit_indicator(user,obj.study,obj.indicator_id)
            if isinstance(obj,Applicability):write=write and access(user,approve=True).filter(pk=scope.pk).exists()
        if isinstance(obj,StudyAssignment):
            from backend.apps.studies.access import can_manage_standard_assignments
            write=can_manage_standard_assignments(user,obj.study)
        return {'write':write,'approve':independent and access(user,approve=True).filter(pk=scope.pk).exists()}
    def get_source_record(self,obj) -> dict | None:
        from backend.apps.records.models import StudyRecordLink
        link=StudyRecordLink.objects.filter(target_id=obj.pk,study_id=getattr(obj,'study_id',None)).select_related('source').first()
        return {'id':str(link.source.record_id),'resource':link.source.resource,'revision':link.source.number,'workspace':link.source.payload.get('workspace')} if link else None
    def get_validators(self):
        # Nullable dual ownership needs conditional identity checks, not DRF's
        # unconditional required study field from the legacy unique constraints.
        return [] if 'workspace' in self.fields else super().get_validators()
    def validate(self,attrs):
        study=attrs.get('study',getattr(self.instance,'study',None))
        workspace=attrs.get('workspace',getattr(self.instance,'workspace',None)) if 'workspace' in self.fields else None
        if bool(study)==bool(workspace): raise serializers.ValidationError('Select exactly one study or record workspace.')
        if self.instance and (getattr(study,'pk',None)!=self.instance.study_id or getattr(workspace,'pk',None)!=getattr(self.instance,'workspace_id',None)):
            raise serializers.ValidationError('Record ownership cannot be changed.')
        require_record_scope(self.context['request'].user,workspace or study)
        user=self.context['request'].user
        if self.instance:
            from backend.apps.records.access import require_course_related_write
            require_course_related_write(user,self.instance)
        if self.Meta.model in (IndicatorResponse,EvidenceLink,Applicability):
            from backend.apps.studies.access import require_indicator_write
            if self.instance:require_indicator_write(user,self.instance.study,self.instance.indicator_id)
            require_indicator_write(user,study,attrs.get('indicator_id',getattr(self.instance,'indicator_id','')))
        if self.Meta.model is StudyAssignment:
            from backend.apps.studies.access import require_assignment_manage
            require_assignment_manage(user,study)
        if self.Meta.model is AcademicDataset:
            payload=attrs.get('payload',getattr(self.instance,'payload',{}))
            if payload.get('course_id'):
                from backend.api.permissions import require_course_access
                try:course=CourseRecord.objects.get(pk=payload['course_id'])
                except (CourseRecord.DoesNotExist,ValueError,TypeError,DjangoValidationError):
                    raise serializers.ValidationError('The linked course is unavailable.')
                require_course_access(user,course,write=True)
        assigned=attrs.get('assigned_to')
        if assigned: require_record_scope(assigned,workspace or study,write=True)
        if 'workspace' in self.fields:
            attrs.setdefault('source_scope_key',getattr(self.instance,'source_scope_key',''))
            # Preserve database identities and return actionable errors before save.
            model=self.Meta.model
            for constraint in model._meta.constraints:
                fields=getattr(constraint,'fields',())
                if not fields or not any(x in fields for x in ('study','workspace')): continue
                values={key:attrs.get(key,getattr(self.instance,key,None)) for key in fields}
                if any(v is None for v in values.values()): continue
                matches=model.objects.filter(**values)
                if self.instance: matches=matches.exclude(pk=self.instance.pk)
                if matches.exists(): raise serializers.ValidationError('A record with this identity already exists in this reporting period.')
        return attrs

class ApplicabilitySerializer(StudyBoundSerializer):
    class Meta:
        model=Applicability; fields='__all__'; read_only_fields=['id','study','indicator_id','created_at','updated_at']
    def validate(self,attrs):
        attrs=super().validate(attrs)
        if not attrs.get('applicable',self.instance.applicable) and not attrs.get('reason',self.instance.reason).strip():
            raise serializers.ValidationError('Exclusions require a reason.')
        return attrs

class ResponseSerializer(StudyBoundSerializer):
    class Meta:
        model=IndicatorResponse; fields='__all__'; read_only_fields=['id','created_at','updated_at','revision']
    def validate(self,attrs):
        attrs=super().validate(attrs); study=attrs.get('study',getattr(self.instance,'study',None))
        indicator_id=attrs.get('indicator_id',getattr(self.instance,'indicator_id',None))
        mapping=indicator_map(study)
        if indicator_id not in mapping: raise serializers.ValidationError('Indicator is not in the study framework.')
        if self.instance and indicator_id!=self.instance.indicator_id: raise serializers.ValidationError('Indicator cannot be changed.')
        answers=attrs.get('requirement_answers',getattr(self.instance,'requirement_answers',{}))
        if not isinstance(answers,dict): raise serializers.ValidationError('Requirement answers must be an object.')
        allowed={r['id'] for r in mapping[indicator_id][1].get('requirements',[])}
        for key,answer in answers.items():
            if key not in allowed or not isinstance(answer,dict): raise serializers.ValidationError('Invalid requirement answer.')
            if not isinstance(answer.get('not_applicable',False),bool): raise serializers.ValidationError('Applicability must be a boolean.')
            if not all(isinstance(answer.get(k,''),str) for k in ('notes','reason')): raise serializers.ValidationError('Answer notes and reasons must be text.')
            if answer.get('not_applicable') and not answer.get('reason','').strip(): raise serializers.ValidationError('Not applicable requires justification.')
        return attrs

class EvidenceVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model=EvidenceVersion
        fields=['id','number','original_name','sha256','size','scan_status','scan_detail','scan_attempts','next_scan_at','created_at']

class EvidenceSerializer(StudyBoundSerializer):
    generated_source=serializers.SerializerMethodField()
    def get_generated_source(self,obj) -> dict | None:
        from backend.apps.publishing.generated_evidence import generated_provenance
        return generated_provenance(obj)
    versions=EvidenceVersionSerializer(many=True,read_only=True)
    file=serializers.FileField(write_only=True,required=True)
    class Meta:
        model=Evidence; fields=['id','generated_source','study','workspace','revision','assigned_to','approved_revision','submitted_revision','review_state','review_feedback','reviewed_source','source_scope_key','approved_by','permissions','source_record','title','code','current_version','created_by','created_at','updated_at','versions','file','description','issuer','coverage_period','confidentiality','valid_from','valid_until']
        read_only_fields=['submitted_revision','revision','approved_revision','approved_by','created_by', 'id','current_version','created_by','created_at','updated_at','versions']

    def validate(self,attrs):
        attrs=super().validate(attrs)
        if self.instance and 'file' in attrs: raise serializers.ValidationError('Use the versions endpoint to replace an evidence file.')
        start=attrs.get('valid_from',getattr(self.instance,'valid_from',None)); end=attrs.get('valid_until',getattr(self.instance,'valid_until',None))
        if start and end and end<start:
            raise serializers.ValidationError('Evidence expiry precedes issue date.')
        return attrs

class EvidenceLinkSerializer(StudyBoundSerializer):
    class Meta:
        model=EvidenceLink; fields='__all__'; read_only_fields=['id','created_at','updated_at']
    def validate(self,attrs):
        attrs=super().validate(attrs); study=attrs.get('study',getattr(self.instance,'study',None))
        indicator_id=attrs.get('indicator_id',getattr(self.instance,'indicator_id',None))
        requirement_id=attrs.get('requirement_id',getattr(self.instance,'requirement_id',None))
        version=attrs.get('evidence_version',getattr(self.instance,'evidence_version',None))
        mapping=indicator_map(study)
        if indicator_id not in mapping or requirement_id not in {r['id'] for r in mapping[indicator_id][1].get('requirements',[])}:
            raise serializers.ValidationError('Requirement is not in this framework indicator.')
        if version.evidence.study_id!=study.pk: raise serializers.ValidationError('Evidence must belong to this study.')
        if version.scan_status!='accepted': raise serializers.ValidationError('Evidence must pass the malware scan before linking.')
        return attrs

class CourseSerializer(StudyBoundSerializer):
    workflow_summary=serializers.SerializerMethodField()
    workspace_context=serializers.SerializerMethodField()
    def get_workflow_summary(self,obj) -> dict:
        from backend.apps.records.course_workflow import stage_state
        task=getattr(obj,'workflow_task',None)
        if obj.workspace_id:
            specification=stage_state(obj,'specification')['state'];complete=stage_state(obj,'complete_file')['state']
        else:
            provenance=obj.payload.get('_workflow_provenance',{})
            specification='approved' if obj.approved_revision==obj.revision else 'draft'
            complete='approved' if specification=='approved' and provenance.get('stage')=='complete_file' and provenance.get('decision_id') else 'draft'
        return {'assigned_to':str(obj.assigned_to_id) if obj.assigned_to_id else None,'assigned_to_name':(obj.assigned_to.get_full_name() or obj.assigned_to.username) if obj.assigned_to_id else None,'reviewer':str(task.reviewer_id) if task and task.reviewer_id else None,'reviewer_name':(task.reviewer.get_full_name() or task.reviewer.username) if task and task.reviewer_id else None,'due_at':task.due_at.isoformat() if task and task.due_at else None,'specification_state':specification,'complete_file_state':complete}
    def get_workspace_context(self,obj) -> dict:
        scope=obj.workspace if obj.workspace_id else obj.study
        info=obj.payload.get('course_info',{})
        return {'faculty':str(scope.faculty_id),'program':str(scope.program_id) if scope.program_id else None,'academic_year':scope.academic_year if obj.workspace_id else info.get('academic_year',scope.academic_year),'semester':scope.semester if obj.workspace_id else info.get('semester','year'),'faculty_name':scope.faculty.name,'program_name':scope.program.name if scope.program_id else ''}
    approved_course_revisions=serializers.SerializerMethodField()
    def get_approved_course_revisions(self,obj) -> dict:
        from backend.apps.records.models import RecordRevision
        decisions=list(obj.stage_decisions.all())
        specification=max((decision.course_revision for decision in decisions if decision.stage=='specification' and decision.state=='approved'),default=None)
        if specification is None and obj.workspace_id:specification=RecordRevision.objects.filter(resource='courses',record_id=obj.pk,reviews__approved=True).order_by('-number').values_list('number',flat=True).first()
        complete=max((decision.course_revision for decision in decisions if decision.stage=='complete_file' and decision.state=='approved'),default=None)
        if not obj.workspace_id:
            provenance=obj.payload.get('_workflow_provenance',{})
            specification=obj.approved_revision
            complete=obj.approved_revision if provenance.get('stage')=='complete_file' and provenance.get('decision_id') else None
        return {'specification':specification,'complete_file':complete}
    def to_representation(self,instance):
        data=super().to_representation(instance)
        from backend.apps.records.examinations import redact_course_payload
        data['payload']=redact_course_payload(instance,self.context['request'].user,data['payload'])
        return data
    class Meta:
        model=CourseRecord; fields='__all__'; read_only_fields=['submitted_revision','definition','revision','approved_revision','approved_by','created_by', 'id','created_at','updated_at','revision']
    def validate_payload(self,value):
        from pydantic import ValidationError as PydanticError
        from backend.models.course_data import FullCourseData
        if not isinstance(value,dict): raise serializers.ValidationError('Course payload must be an object.')
        try:
            result=FullCourseData.model_validate(value).model_dump(mode='json')
            if '_supporting_evidence' in value:
                refs=value['_supporting_evidence']
                if not isinstance(refs,dict) or any(not isinstance(items,list) for items in refs.values()):
                    raise serializers.ValidationError('Supporting evidence must map folder IDs to reference lists.')
                result['_supporting_evidence']=refs
            return result
        except (PydanticError,TypeError,ValueError) as exc: raise serializers.ValidationError(str(exc)[:2000])

    def validate(self,attrs):
        if self.instance and 'assigned_to' in attrs:raise serializers.ValidationError({'assigned_to':'Use the course assignment endpoint to change responsibility without invalidating academic approval.'})
        if 'course_code' in attrs:attrs['course_code']=attrs['course_code'].strip().upper()
        attrs=super().validate(attrs); study=attrs.get('workspace',getattr(self.instance,'workspace',None)) or attrs.get('study',getattr(self.instance,'study',None))
        assigned=attrs.get('assigned_to')
        if assigned and not assigned.is_active:raise serializers.ValidationError({'assigned_to':'Choose an active eligible author.'})
        if not self.instance and assigned and assigned.pk!=self.context['request'].user.pk and hasattr(study,'semester'):
            from backend.apps.records.course_workflow import can_assign
            if not can_assign(self.context['request'].user,study):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('A faculty/program administrator assigns a different responsible author.')
        from copy import deepcopy
        from types import SimpleNamespace
        from backend.apps.records.course_workflow import normalize_period,validate_sources
        payload=deepcopy(attrs.get('payload',getattr(self.instance,'payload',{})))
        info=payload.setdefault('course_info',{})
        # The envelope is the canonical offering identity; never store divergent copies.
        code=str(attrs.get('course_code',getattr(self.instance,'course_code',''))).strip().upper()
        title=attrs.get('title',getattr(self.instance,'title',''))
        attrs['course_code']=code
        info['course_code']=code;info['course_name']=title
        if hasattr(study,'semester'):
            year=info.get('academic_year','')
            if year and normalize_period(year)!=normalize_period(study.academic_year):raise serializers.ValidationError({'course_info.academic_year':'The academic year must match this offering workspace.'})
            info['academic_year']=study.academic_year
            if study.semester!='year':
                semester=str(info.get('semester','')).strip().lower()
                if semester and semester!=study.semester:raise serializers.ValidationError({'course_info.semester':'The semester must match this offering workspace.'})
                info['semester']=study.semester.title()
            info['faculty']=study.faculty.name
            if study.program_id:info['academic_program']=study.program.name
            validate_sources(SimpleNamespace(payload=payload,workspace=study,workspace_id=study.pk,course_code=code),require=False)
        from backend.apps.improvement.models import ImprovementAction
        action_ids=payload.get('course_report',{}).get('improvement_action_ids',[])
        if not isinstance(action_ids,list) or len(action_ids)>100 or len(set(str(x) for x in action_ids))!=len(action_ids):raise serializers.ValidationError('Improvement references must be a unique list of at most 100 scoped tasks.')
        try:
            if ImprovementAction.objects.filter(pk__in=action_ids,**owner_filter(study)).count()!=len(action_ids):raise serializers.ValidationError('Improvement tasks must belong to this offering workspace.')
        except (ValueError,TypeError,DjangoValidationError) as exc:raise serializers.ValidationError('Choose valid improvement task references.') from exc
        attrs['payload']=payload
        if not isinstance(payload.get('examinations',[]),list) or len(payload.get('examinations',[]))>100:raise serializers.ValidationError('Use at most 100 examination instances per offering.')
        exam_ids=[]
        for exam in payload.get('examinations',[]):
            if not isinstance(exam,dict) or not isinstance(exam.get('id'),str) or not exam['id'] or len(exam['id'])>100:raise serializers.ValidationError('Every examination requires a stable ID of at most 100 characters.')
            if exam['id'] in exam_ids:raise serializers.ValidationError('Examination IDs must be unique.')
            exam_ids.append(exam['id'])
            if 'confidential' in exam and not isinstance(exam['confidential'],bool):raise serializers.ValidationError('Examination confidentiality must be a boolean.')
            if exam.get('confidential') is False:
                from backend.apps.records.course_workflow import can_assign
                if not can_assign(self.context['request'].user,study):raise serializers.ValidationError('Only authorized faculty/program administrators can release examination confidentiality.')
            if not isinstance(exam.get('questions',[]),list) or len(exam.get('questions',[]))>500:raise serializers.ValidationError('Use at most 500 structured examination questions.')
            if not isinstance(exam.get('evidence',[]),list):raise serializers.ValidationError('Examination evidence must be a list.')
            for ref in exam.get('evidence',[]):
                try:exists=isinstance(ref,dict) and EvidenceVersion.objects.filter(pk=ref.get('version_id'),evidence_id=ref.get('evidence_id'),**owner_filter(study,'evidence__')).exists()
                except (ValueError,TypeError,DjangoValidationError):exists=False
                if not exists:raise serializers.ValidationError('Examination evidence must belong to the offering workspace.')
        for folder,refs in payload.get('_supporting_evidence',{}).items():
            if not isinstance(folder,str) or len(folder)>100: raise serializers.ValidationError('Invalid supporting evidence folder.')
            for ref in refs:
                if not isinstance(ref,dict) or not ref.get('version_id') or not ref.get('evidence_id'):
                    raise serializers.ValidationError('Supporting evidence reference is incomplete.')
                try:
                    exists=EvidenceVersion.objects.filter(pk=ref['version_id'],evidence_id=ref['evidence_id'],**owner_filter(study,'evidence__')).exists()
                except (ValueError,DjangoValidationError): exists=False
                if not exists: raise serializers.ValidationError('Supporting evidence version is unavailable in this study.')
                if not all(isinstance(ref.get(key,''),str) for key in ('name','mime')):
                    raise serializers.ValidationError('Supporting evidence metadata must be text.')
        return attrs

class SectionSerializer(StudyBoundSerializer):
    class Meta:
        model=StudySection; fields='__all__'; read_only_fields=['id','created_at','updated_at','revision']

class ReviewSerializer(StudyBoundSerializer):
    class Meta:
        model=ReviewDecision; fields='__all__'; read_only_fields=['id','created_at','updated_at','created_by','study_revision','snapshot']
    def validate(self,attrs):
        attrs=super().validate(attrs)
        if attrs.get('decision')=='approved': raise serializers.ValidationError('Use the study approval endpoint to approve a frozen snapshot.')
        study=attrs.get('study'); indicator=attrs.get('indicator_id','')
        if indicator and indicator not in indicator_map(study): raise serializers.ValidationError('Unknown indicator.')
        return attrs

class KPISerializer(StudyBoundSerializer):
    class Meta:
        model=KPIObservation; fields='__all__'; read_only_fields=['submitted_revision','revision','approved_revision','approved_by','created_by', 'id','created_at','updated_at','formula_version']
    def validate(self,attrs):
        attrs=super().validate(attrs)
        denominator=attrs.get('denominator',getattr(self.instance,'denominator',None))
        if denominator is not None and denominator<=0: raise serializers.ValidationError('Denominator must be positive.')
        calculation=attrs.get('calculation',getattr(self.instance,'calculation','manual'))
        if calculation=='percentage':
            from decimal import Decimal, localcontext
            numerator=attrs.get('numerator',getattr(self.instance,'numerator',None))
            if numerator is None or numerator<0 or denominator is None:
                raise serializers.ValidationError('A percentage requires a nonnegative numerator and positive denominator.')
            with localcontext() as context:
                context.prec=40
                actual=(numerator/denominator*100).quantize(Decimal('.0001'))
            if abs(actual)>=Decimal('1e14'): raise serializers.ValidationError('Calculated result exceeds the supported numeric range.')
            attrs['actual']=actual
        actual=attrs.get('actual',getattr(self.instance,'actual',None))
        source=attrs.get('source',getattr(self.instance,'source',''))
        if actual is not None and not source.strip(): raise serializers.ValidationError('Actual values require a documented source.')
        owner=attrs.get('owner',getattr(self.instance,'owner',None)); study=attrs.get('workspace',getattr(self.instance,'workspace',None)) or attrs.get('study',getattr(self.instance,'study',None))
        if owner and not owner.is_staff and not (accessible_workspaces(owner,write=True) if hasattr(study,'semester') else accessible_studies(owner,write=True)).filter(pk=study.pk).exists(): raise serializers.ValidationError('KPI owner must have write access to this study.')
        return attrs

class ActionSerializer(StudyBoundSerializer):
    class Meta:
        model=ImprovementAction; fields='__all__'; read_only_fields=['submitted_revision','revision','approved_revision','approved_by','created_by', 'id','created_at','updated_at','impact_reviewed_by']
    def validate(self,attrs):
        attrs=super().validate(attrs); study=attrs.get('workspace',getattr(self.instance,'workspace',None)) or attrs.get('study',getattr(self.instance,'study',None)); owner=attrs.get('owner',getattr(self.instance,'owner',None))
        if owner and not owner.is_staff and not (accessible_workspaces(owner,write=True) if hasattr(study,'semester') else accessible_studies(owner,write=True)).filter(pk=study.pk).exists(): raise serializers.ValidationError('Owner must have write access to this study.')
        status=attrs.get('status',getattr(self.instance,'status','open'))
        if attrs.get('status')=='impact_verified': raise serializers.ValidationError('Use the independent impact-review endpoint to verify closure.')
        from uuid import UUID
        ids=attrs.get('impact_evidence',getattr(self.instance,'impact_evidence',[]))
        try:
            if not isinstance(ids,list) or len(ids)>30: raise ValueError()
            ids=[str(UUID(str(key))) for key in ids]
        except (ValueError,TypeError,AttributeError): raise serializers.ValidationError('Impact evidence must be a list of evidence version identifiers.')
        if len(set(ids))!=len(ids) or EvidenceVersion.objects.filter(pk__in=ids,**owner_filter(study,'evidence__')).count()!=len(ids):
            raise serializers.ValidationError('Impact evidence must belong to this study and contain no duplicates.')
        attrs['impact_evidence']=ids
        if status in ('completed','impact_verified') and not attrs.get('impact',getattr(self.instance,'impact','')).strip(): raise serializers.ValidationError('Completion requires impact evidence or explanation.')
        return attrs

class SurveySerializer(StudyBoundSerializer):
    class Meta:
        model=SurveySummary; fields='__all__'; read_only_fields=['submitted_revision','revision','approved_revision','approved_by','created_by', 'id','created_at','updated_at']
    def validate(self,attrs):
        attrs=super().validate(attrs)
        if attrs.get('responses',getattr(self.instance,'responses',0))>attrs.get('invited',getattr(self.instance,'invited',0)):
            raise serializers.ValidationError('Responses cannot exceed invitations.')
        return attrs

class AuditSerializer(serializers.ModelSerializer):
    class Meta: model=AuditEvent; fields='__all__'

from backend.apps.studies.models import StudyAssignment, RequirementWaiver
class WaiverSerializer(StudyBoundSerializer):
    class Meta:
        model=RequirementWaiver
        fields='__all__'
        read_only_fields=['id','created_at','updated_at','created_by']
    def validate(self,attrs):
        attrs=super().validate(attrs)
        mapping=indicator_map(attrs['study'])
        indicator=mapping.get(attrs['indicator_id'])
        if not indicator or attrs['requirement_id'] not in {r['id'] for r in indicator[1].get('requirements',[])}:
            raise serializers.ValidationError('The requirement must belong to this study framework.')
        if not attrs['reason'].strip(): raise serializers.ValidationError('A reviewer justification is required.')
        return attrs

class AssignmentSerializer(StudyBoundSerializer):
    class Meta:
        model=StudyAssignment; fields='__all__'; read_only_fields=['id','created_at','updated_at']
    def validate(self,attrs):
        attrs=super().validate(attrs); study=attrs.get('study',getattr(self.instance,'study',None))
        user=attrs.get('user',getattr(self.instance,'user',None)); standard=attrs.get('standard_id',getattr(self.instance,'standard_id',''))
        if not accessible_studies(user).filter(pk=study.pk).exists(): raise serializers.ValidationError('Assigned user needs study access.')
        if standard and standard not in {s['id'] for s in study.framework.catalog.get('standards',[])}: raise serializers.ValidationError('Unknown standard.')
        return attrs

from backend.apps.academics.models import AcademicDataset

class DatasetSerializer(StudyBoundSerializer):
    class Meta:
        model = AcademicDataset
        fields = '__all__'
        read_only_fields = ['submitted_revision','revision','approved_revision','approved_by','created_by', 'id','created_at','updated_at','revision','created_by','approved_revision','approved_by']
    def validate(self, attrs):
        from backend.apps.academics.datasets import validate_dataset
        attrs = super().validate(attrs)
        study = attrs.get('workspace',getattr(self.instance,'workspace',None)) or attrs.get('study',getattr(self.instance,'study',None))
        kind = attrs.get('kind',getattr(self.instance,'kind',None))
        period = attrs.get('period',getattr(self.instance,'period',None))
        if self.instance and kind != self.instance.kind:
            raise serializers.ValidationError('Dataset kind cannot change.')
        if kind in ('course_catalog','course_policy') and hasattr(study,'semester'):
            from backend.apps.records.course_workflow import can_assign
            if not can_assign(self.context['request'].user,study):raise serializers.ValidationError('A faculty/program administrator maintains official catalog and policy editions.')
        payload = validate_dataset(kind, attrs.get('payload',getattr(self.instance,'payload',{})), study, self.instance)
        keys = payload.pop('_identity_fields', [])
        if keys:
            qs = study.datasets.filter(kind=kind,period=period)
            if self.instance: qs = qs.exclude(pk=self.instance.pk)
            for key in keys: qs = qs.filter(**{f'payload__{key}':payload[key]})
            if qs.exists(): raise serializers.ValidationError('This period already contains the same cohort, staff member, mapping or assessment observation.')
        attrs['payload'] = payload
        return attrs
