from rest_framework import serializers
from backend.api.permissions import require_scope,accessible_workspaces
from .models import RecordWorkspace,CourseDefinition

class WorkspaceSerializer(serializers.ModelSerializer):
    permissions=serializers.SerializerMethodField()
    class Meta:
        model=RecordWorkspace
        fields='__all__'
        read_only_fields=['id','created_at','updated_at','created_by']
    def get_permissions(self,obj) -> dict:
        user=self.context['request'].user
        return {'write':accessible_workspaces(user,write=True).filter(pk=obj.pk).exists(),'approve':accessible_workspaces(user,approve=True).filter(pk=obj.pk).exists()}
    def validate(self,attrs):
        faculty=attrs.get('faculty');program=attrs.get('program')
        if program and program.faculty_id!=faculty.pk:raise serializers.ValidationError('Program must belong to faculty.')
        require_scope(self.context['request'].user,faculty,program,write=True)
        from .course_workflow import normalize_period
        attrs['academic_year']=normalize_period(attrs['academic_year'])
        attrs.setdefault('semester','year');attrs.setdefault('program',None)
        return attrs

class CourseDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model=CourseDefinition;fields='__all__'

class StudySetupSerializer(serializers.ModelSerializer):
    class Meta:
        from .models import StudySetupPolicy
        model=StudySetupPolicy;fields=['kind','framework','template','profile']

class RecordSelectionSerializer(serializers.Serializer):
    resource=serializers.ChoiceField(choices=['courses','evidence','datasets','kpis','actions','surveys'])
    record_id=serializers.UUIDField()
    revision=serializers.IntegerField(min_value=1,required=False)
    replace=serializers.BooleanField(default=False)
    course_stage=serializers.ChoiceField(choices=['specification','complete_file'],default='specification')

class LegacyImportSerializer(serializers.Serializer):
    resource=serializers.ChoiceField(choices=['courses','evidence','datasets','kpis','actions','surveys'])
    record_id=serializers.UUIDField()
