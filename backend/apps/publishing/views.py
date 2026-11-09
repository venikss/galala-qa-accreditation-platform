from backend.api.permissions import accessible_workspaces,require_record_scope
from django.db.models import Q
from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle

from backend.api.permissions import accessible_studies, require_study_access
from backend.apps.publishing.models import ExportJob
from backend.apps.publishing.serializers import ExportJobSerializer, ExportRequestSerializer
from backend.apps.publishing.tasks import dispatch_export
from backend.apps.studies.models import Study
from backend.apps.studies.services import build_snapshot, readiness
from backend.documents.errors import DocumentError
from backend.documents.registry import source_registry
from backend.documents.selfstudy import selected_payload


class ExportThrottle(UserRateThrottle):
    scope = "exports"
    rate = "10/min"


def visible_exports(user):
    jobs=ExportJob.objects.filter(Q(study__in=accessible_studies(user))|Q(workspace__in=accessible_workspaces(user)))
    from backend.apps.records.examinations import can_read_confidential,has_confidential_exams
    denied=[]
    for job in jobs.select_related('workspace','study','snapshot','record_snapshot'):
        from backend.apps.records.access import export_accessible
        if not export_accessible(user,job):
            denied.append(job.pk);continue
        if not can_read_confidential(user,job.workspace or job.study) and has_confidential_exams(job.frozen_snapshot.payload):denied.append(job.pk)
    return jobs.exclude(pk__in=denied)

class ExportListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        return [ExportThrottle()] if self.request.method == "POST" else super().get_throttles()

    def get(self, request):
        jobs = visible_exports(request.user).select_related("study","workspace")
        if request.query_params.get("study_id"):
            from rest_framework import serializers
            try:
                study_id = serializers.UUIDField().run_validation(request.query_params["study_id"])
            except serializers.ValidationError:
                raise ValidationError({"study_id": "A valid study UUID is required."})
            jobs = jobs.filter(study_id=study_id)
        if request.query_params.get("workspace_id"):
            from backend.api.views import uuid_filter
            jobs=jobs.filter(workspace_id=uuid_filter(request.query_params["workspace_id"]))
        jobs = jobs[:100]
        return Response(ExportJobSerializer(jobs, many=True).data)

    def post(self, request):
        serializer = ExportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data.get('workspace_id'):
            from backend.apps.records.exports import create_course_export
            job=create_course_export(request.user,dict(data))
            return Response(ExportJobSerializer(job).data,status=202)
        with transaction.atomic():
            study = get_object_or_404(Study.objects.select_for_update(), pk=data.pop("study_id"))
            require_study_access(request.user, study)
            from backend.apps.records.access import snapshot_accessible
            from backend.apps.studies.services import snapshot_payload
            if not snapshot_accessible(request.user,snapshot_payload(study),study):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('This study contains courses outside your assigned course access. Request an individual accessible course export instead.')
            from backend.apps.records.examinations import can_read_confidential,has_confidential_exams
            if not can_read_confidential(request.user,study) and has_confidential_exams(__import__('backend.apps.studies.services',fromlist=['snapshot_payload']).snapshot_payload(study)):
                raise ValidationError('Examination capability is required to export confidential course-file content.')
            if ExportJob.objects.filter(created_by=request.user, status__in=["queued", "running"]).count() >= 5:
                return Response({"detail": "Five document requests are already pending. Wait for them to finish."}, status=429)
            if data["approved_only"]:
                if not readiness(study)["ready"]:
                    raise ValidationError({"approved_only":"The current study is no longer ready. Review changed, expired, unavailable or unaccepted evidence before publishing."})
                if study.status != "approved":
                    raise ValidationError({"approved_only": "The study is not currently approved."})
                snapshot = study.snapshots.filter(approved=True, revision=study.revision).order_by("-created_at").first()
                if snapshot is None:
                    raise ValidationError({"approved_only": "The current study revision has no approved snapshot."})
            else:
                snapshot = build_snapshot(study, request.user)
            if not snapshot_accessible(request.user,snapshot.payload,study):
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('This frozen study contains courses outside your assigned course access.')
            try:
                selected_payload(snapshot.payload, data["scope"], data["selection_id"])
            except DocumentError as exc:
                raise ValidationError({"scope": str(exc)}) from exc
            if data.get("course_id") and not any(str(item["id"]) == str(data["course_id"]) for item in snapshot.payload.get("courses", [])):
                raise ValidationError({"course_id": "This course is not in the frozen study."})
            if data['kind'] in ('program-specification','program-report','qualification-description'):
                from backend.documents.program import select_dataset
                try:record=select_dataset(snapshot.payload,data['kind'],data.get('dataset_id'))
                except DocumentError as exc:raise ValidationError({'dataset_id':str(exc)}) from exc
                data['dataset_id']=record['id']
            job = ExportJob.objects.create(study=study, snapshot=snapshot, created_by=request.user, **data)
            transaction.on_commit(lambda: dispatch_export(str(job.id)))
        job.refresh_from_db()
        return Response(ExportJobSerializer(job).data, status=status.HTTP_202_ACCEPTED)


class ExportDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        job = get_object_or_404(visible_exports(request.user), pk=pk)
        return Response(ExportJobSerializer(job).data)


class ExportDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        job = get_object_or_404(visible_exports(request.user), pk=pk)
        if job.status != "succeeded" or not job.artifact:
            return Response({"detail": "The export is not available.", "status": job.status}, status=409)
        try:
            stream = job.artifact.open("rb")
        except (OSError, FileNotFoundError):
            return Response({"detail": "The generated file is missing; create a new export."}, status=410)
        import hashlib
        digest = hashlib.sha256()
        size = 0
        try:
            while chunk := stream.read(65536):
                digest.update(chunk)
                size += len(chunk)
                if size > 100 * 1024 * 1024:
                    break
            valid = size == job.artifact_size and digest.hexdigest() == job.artifact_sha256
            if not valid:
                stream.close()
                ExportJob.objects.filter(pk=job.pk).update(status="failed", error_code="artifact_integrity_failed", error_message="The saved export failed checksum verification; generate it again.")
                return Response({"detail": "The saved export failed checksum verification; generate it again."}, status=410)
            stream.seek(0)
        except OSError:
            stream.close()
            return Response({"detail": "The export could not be verified from storage."}, status=410)
        types = {"zip": "application/zip", "pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
        response = FileResponse(stream, as_attachment=True, filename=job.filename, content_type=types[job.format])
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response


class TemplateRegistryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(source_registry())


class BackupRestoreView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from backend.apps.publishing.backup import restore_backup
        from rest_framework import serializers
        class RestoreRequest(serializers.Serializer):
            file = serializers.FileField()
            faculty = serializers.UUIDField()
            program = serializers.UUIDField(required=False, allow_null=True)
            title = serializers.CharField(max_length=300)
            academic_year = serializers.CharField(max_length=30)
            cycle = serializers.CharField(max_length=100)
        data = RestoreRequest(data=request.data)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        upload = values.pop("file")
        from django.db import IntegrityError
        try:
            study, record, queued = restore_backup(upload, values, request)
        except (KeyError, TypeError, ValueError, AttributeError, IntegrityError) as exc:
            raise ValidationError({"file": "The archive contains invalid or conflicting study records."}) from exc
        return Response({"study_id": str(study.id), "restore_id": str(record.id), "status": "draft", "scanner_queued": queued,
                         "detail": "Restored as a new draft. Evidence must pass a new scan. Review provenance is retained without importing approval or user permissions."}, status=201)

class ExportCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        from django.utils import timezone
        from backend.apps.studies.services import audit
        with transaction.atomic():
            job = get_object_or_404(visible_exports(request.user).select_for_update(),pk=pk)
            if job.created_by_id != request.user.pk:
                require_record_scope(request.user,job.workspace if job.workspace_id else job.study,approve=True)
            if job.status not in ('queued','running'):
                raise ValidationError('Only pending or running export jobs can be cancelled.')
            job.status = 'cancelled'
            job.lease_token = job.lease_expires_at = None
            job.finished_at = timezone.now()
            job.error_code = ''
            job.error_message = 'Cancelled. An active conversion may finish its bounded processing, but its output will be discarded.'
            job.save(update_fields=['status','lease_token','lease_expires_at','finished_at','error_code','error_message'])
            audit(request.user,'export.cancelled',job,job.study)
        return Response(ExportJobSerializer(job).data)

class ExportEvidenceView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request,pk):
        from backend.apps.publishing.generated_evidence import register_generated_evidence
        job=get_object_or_404(visible_exports(request.user),pk=pk)
        item=register_generated_evidence(job,request.user)
        return Response({'id':str(item.pk),'evidence_id':str(item.evidence_id),'source':item.source,'scan_required':True,'review_required':True},status=201)
