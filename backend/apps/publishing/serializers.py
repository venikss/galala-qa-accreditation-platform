from rest_framework import serializers
from backend.apps.publishing.models import ExportJob


class ExportRequestSerializer(serializers.Serializer):
    study_id = serializers.UUIDField(required=False)
    workspace_id = serializers.UUIDField(required=False)
    scope = serializers.ChoiceField(choices=["study", "standard", "indicator", "course"], default="study")
    selection_id = serializers.CharField(max_length=100, allow_blank=True, default="")
    course_id = serializers.UUIDField(required=False, allow_null=True)
    dataset_id = serializers.UUIDField(required=False,allow_null=True)
    format = serializers.ChoiceField(choices=["docx", "zip", "pdf"], default="zip")
    kind = serializers.ChoiceField(choices=["qualification-description", "program-specification", "program-report", "self-study", "review", "evidence-package", "study-backup", "course-package", "course-spec", "course-report", "course-matrix", "teaching-matrix", "assessment-matrix", "blueprint-written"], default="self-study")
    approved_only = serializers.BooleanField(default=False)

    def validate(self, attrs):
        if attrs.get('dataset_id') and attrs['kind'] not in ('program-specification','program-report','qualification-description'):
            raise serializers.ValidationError('A program record selection is only valid for program document exports.')
        if bool(attrs.get('study_id'))==bool(attrs.get('workspace_id')):
            raise serializers.ValidationError('Select exactly one study or record workspace.')
        if attrs.get('workspace_id') and (not attrs.get('course_id') or attrs['scope']!='course' or attrs['kind'] in ('self-study','review','evidence-package','study-backup','program-specification','program-report','qualification-description')):
            raise serializers.ValidationError('Record workspace exports require one course document or course package.')
        if attrs.get('study_id') and attrs['scope']=='course':
            raise serializers.ValidationError('Select the study scope for a study-owned course.')
        if attrs['kind'] in ('program-specification','program-report','qualification-description') and attrs['scope'] != 'study':
            raise serializers.ValidationError({'scope':'Program documents require the complete study scope.'})
        if attrs["scope"] not in ("study","course") and not attrs["selection_id"]:
            raise serializers.ValidationError({"selection_id": "Select an indicator or standard."})
        if attrs["kind"] in {"evidence-package", "study-backup"} and attrs["format"] != "zip":
            raise serializers.ValidationError({"format": "Evidence packages and backups require ZIP format."})
        if attrs["kind"] == "study-backup" and attrs["scope"] != "study":
            raise serializers.ValidationError({"scope": "A backup must contain the complete study."})
        if attrs["kind"].startswith("course-") or attrs["kind"] in {"teaching-matrix", "assessment-matrix", "blueprint-written"}:
            if not attrs.get("course_id"):
                raise serializers.ValidationError({"course_id": "Select a persisted course file."})
            if attrs["kind"] == "course-package" and attrs["format"] != "zip":
                raise serializers.ValidationError({"format": "A course package requires ZIP format."})
            if attrs["kind"] != "course-package" and attrs["format"] == "zip":
                raise serializers.ValidationError({"format": "Select DOCX or PDF for an individual course document."})
        return attrs


class ExportJobSerializer(serializers.ModelSerializer):
    evidence_id=serializers.SerializerMethodField()
    def get_evidence_id(self,obj) -> str | None:
        item=getattr(obj,'evidence_registration',None)
        return str(item.evidence_id) if item else None
    study_id = serializers.UUIDField(read_only=True,allow_null=True)
    workspace_id = serializers.UUIDField(read_only=True,allow_null=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = ExportJob
        fields = ["id", "evidence_id", "study_id", "workspace_id", "scope", "selection_id", "course_id", "dataset_id", "kind", "format", "approved_only", "status", "progress", "error_code", "error_message", "artifact_sha256", "artifact_size", "filename", "created_at", "started_at", "finished_at", "download_url"]
        read_only_fields = fields

    def get_download_url(self, obj) -> str | None:
        return f"/api/v1/exports/{obj.pk}/download/" if obj.status == "succeeded" else None
