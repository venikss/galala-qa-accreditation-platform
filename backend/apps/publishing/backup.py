"""Study backup validation and safe restoration into a fresh draft scope.

Backup checksums detect corruption; they are not signatures. Imported approvals,
identities and scanner judgments are never trusted as live permissions/status.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import PurePosixPath
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from rest_framework.exceptions import ValidationError

from backend.apps.evidence.models import Evidence, EvidenceLink, EvidenceVersion
from backend.apps.evidence.services import validate_upload
from backend.apps.frameworks.models import FrameworkVersion, TemplateVersion
from backend.apps.publishing.models import RestoreRecord
from backend.apps.studies.models import Applicability, IndicatorResponse, Study
from backend.apps.studies.services import audit, indicator_map, initialize_applicability
from backend.api.serializers import DatasetSerializer, ActionSerializer, CourseSerializer, EvidenceSerializer, KPISerializer, ResponseSerializer, SectionSerializer, StudySerializer, SurveySerializer
from backend.documents.errors import DocumentError

MAX_ARCHIVE = 100 * 1024 * 1024
MAX_RECORDS = 5000


def validate_backup(upload):
    if upload.size <= 0 or upload.size > MAX_ARCHIVE:
        raise ValidationError({"file": "Backup is empty or exceeds the 100 MB limit."})
    try:
        with zipfile.ZipFile(upload) as archive:
            infos = archive.infolist()
            names = [x.filename for x in infos]
            if len(infos) > 2000 or len(set(names)) != len(names) or sum(x.file_size for x in infos) > MAX_ARCHIVE:
                raise ValidationError({"file": "Backup exceeds expansion limits or has duplicate paths."})
            for item in infos:
                path = PurePosixPath(item.filename)
                if item.flag_bits & 1 or path.is_absolute() or ".." in path.parts or "\\" in item.filename or str(path) != item.filename:
                    raise ValidationError({"file": "Backup contains unsafe paths or encryption."})
            if "manifest.json" not in names or "study.json" not in names:
                raise ValidationError({"file": "Backup manifest or study data is missing."})
            if archive.getinfo("manifest.json").file_size > 2 * 1024 * 1024 or archive.getinfo("study.json").file_size > 10 * 1024 * 1024:
                raise ValidationError({"file": "Backup metadata exceeds limits."})
            manifest = json.loads(archive.read("manifest.json"))
            if not isinstance(manifest, dict) or manifest.get("schema") != "galala-study-backup/v1":
                raise ValidationError({"file": "Unsupported backup schema."})
            files = manifest.get("files")
            if not isinstance(files, list) or any(not isinstance(x, dict) for x in files):
                raise ValidationError({"file": "Invalid backup manifest."})
            expected = [x.get("path") for x in files]
            if len(set(expected)) != len(expected) or set(names) != set(expected) | {"manifest.json"}:
                raise ValidationError({"file": "Backup file inventory does not match its manifest."})
            contents = {}
            for item in files:
                path = item["path"]
                data = archive.read(path)
                if len(data) != item.get("size") or hashlib.sha256(data).hexdigest() != item.get("sha256"):
                    raise ValidationError({"file": "Backup checksum validation failed."})
                if path != "study.json" and not path.startswith("evidence/"):
                    raise ValidationError({"file": "Backup contains an unsupported file entry."})
                contents[path] = data
            payload = json.loads(contents["study.json"])
    except (zipfile.BadZipFile, KeyError, ValueError, TypeError, RuntimeError) as exc:
        raise ValidationError({"file": "Backup is malformed or unreadable."}) from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("study"), dict) or not isinstance(payload.get("framework"), dict):
        raise ValidationError({"file": "Backup study has an invalid shape."})
    if hashlib.sha256(contents["study.json"]).hexdigest() != manifest.get("payload_sha256"):
        raise ValidationError({"file": "Backup study hash does not match the manifest."})
    for key in ("responses", "sections", "evidence", "evidence_links", "courses", "kpis", "actions", "surveys", "reviews", "applicability", "datasets"):
        records = payload.get(key, [])
        if not isinstance(records, list) or len(records) > MAX_RECORDS or any(not isinstance(x, dict) for x in records):
            raise ValidationError({"file": f"Invalid {key} records."})
    return payload, manifest, contents


def _restore_record(serializer_class, source, allowed, study, request):
    data = {key: source[key] for key in allowed if key in source}
    data["study"] = str(study.pk)
    if "source_scope_key" in source:data["source_scope_key"]=source["source_scope_key"]
    serializer = serializer_class(data=data, context={"request": request,"restore_source_scope":True})
    serializer.is_valid(raise_exception=True)
    result = serializer.save(**({'created_by':request.user} if serializer_class is DatasetSerializer else {}))
    if serializer_class is ResponseSerializer:
        from backend.apps.studies.models import NarrativeRevision
        NarrativeRevision.objects.create(response=result, number=1, payload=data, created_by=request.user)
    elif issubclass(serializer_class,CourseSerializer):
        from backend.apps.academics.models import CourseRevision
        CourseRevision.objects.create(course=result, number=1, payload=result.payload, created_by=request.user)
    elif serializer_class is DatasetSerializer:
        from backend.apps.academics.models import DatasetRevision
        DatasetRevision.objects.create(dataset=result,number=1,payload=data,created_by=request.user)
    elif serializer_class is SectionSerializer:
        from backend.apps.selfstudy.models import SectionRevision
        SectionRevision.objects.create(section=result, number=1, payload=data, created_by=request.user)
    audit(request.user, 'created', result, study, {'restored': True})
    return result


def restore_backup(upload, destinations, request):
    payload, manifest, contents = validate_backup(upload)
    framework_catalog = payload["framework"]
    framework = FrameworkVersion.objects.filter(key=framework_catalog.get("id"), version=framework_catalog.get("version")).first()
    if framework is None or framework.catalog != framework_catalog:
        raise ValidationError({"file": "The exact framework version must be registered before restoring this study."})
    created_files = []
    try:
        with transaction.atomic():
            study_data = {**destinations, "framework": str(framework.pk), "profile": payload["study"].get("profile", "full")}
            if payload.get("template"):
                template = TemplateVersion.objects.filter(sha256=payload["template"].get("sha256")).first()
                if template is None:
                    raise ValidationError({"file": "The exact template version must be registered before restoring this study."})
                study_data["template"] = str(template.pk)
            serializer = StudySerializer(data=study_data, context={"request": request})
            serializer.is_valid(raise_exception=True)
            study = serializer.save(created_by=request.user,collection_plan_required=True)
            mapping = indicator_map(study)
            initialize_applicability(study)
            for item in payload.get("applicability", []):
                if item.get("indicator_id") not in mapping or not isinstance(item.get("applicable"), bool):
                    raise ValidationError({"file": "Backup contains an invalid applicability decision."})
                if not item["applicable"] and not str(item.get("reason", "")).strip():
                    raise ValidationError({"file": "An exclusion is missing justification."})
                # Applicability decisions are approvals, not portable content. Keep
                # the template baseline; retain imported decisions only in the
                # RestoreRecord provenance for an authorized reviewer to revisit.
            for item in payload.get("responses", []):
                _restore_record(ResponseSerializer, item, ["indicator_id", "narrative", "strengths", "weaknesses", "compliance", "requirement_answers"], study, request)
            for item in payload.get("sections", []):
                _restore_record(SectionSerializer, item, ["key", "title", "content", "order"], study, request)
            for item in payload.get("kpis", []):
                _restore_record(KPISerializer, item, ["code", "title", "unit", "baseline", "target", "actual", "denominator", "numerator", "definition", "calculation", "interpretation", "source", "period"], study, request)
            action_pairs = [];action_map={}
            for item in payload.get("actions", []):
                # Foreign identity references are provenance only; assign owners again.
                restored_action = _restore_record(ActionSerializer, {**item, "owner": None, "status":"completed" if item.get("status")=="impact_verified" else item.get("status","open")}, ["title", "description", "owner", "deadline", "status", "target", "impact", "resources"], study, request)
                action_pairs.append((item,restored_action));action_map[str(item.get('id'))]=str(restored_action.pk)
            for item in payload.get("surveys", []):
                _restore_record(SurveySerializer, item, ["title", "audience", "period", "invited", "responses", "findings", "follow_up", "instrument_version", "limitations"], study, request)
            version_map = {}
            evidence_map = {}
            from backend.apps.publishing.tasks import safe_filename
            for item in payload.get("evidence", []):
                if not isinstance(item.get("versions"), list):
                    raise ValidationError({"file": "Invalid evidence versions."})
                metadata = {key: item[key] for key in ["title", "code", "source_scope_key", "description", "issuer", "coverage_period", "confidentiality", "valid_from", "valid_until"] if key in item}
                metadata["study"] = str(study.pk)
                serializer = EvidenceSerializer(data=metadata, partial=True, context={"request": request,"restore_source_scope":True})
                serializer.is_valid(raise_exception=True)
                evidence = serializer.save(created_by=request.user)
                evidence_map[str(item["id"])] = evidence
                for pinned in sorted(item["versions"], key=lambda x: x.get("number", 0)):
                    old_id = str(pinned["id"])
                    if old_id in version_map:
                        raise ValidationError({"file": "Duplicate evidence identity."})
                    path = f"evidence/{old_id}/{safe_filename(pinned['original_name'])}"
                    raw = contents.get(path)
                    if raw is None or len(raw) != pinned.get("size") or hashlib.sha256(raw).hexdigest() != pinned.get("sha256"):
                        raise ValidationError({"file": "An evidence binary is missing or corrupt."})
                    incoming = SimpleUploadedFile(safe_filename(pinned["original_name"]), raw)
                    name, digest = validate_upload(incoming)
                    number = pinned.get("number")
                    if not isinstance(number, int) or number < 1:
                        raise ValidationError({"file": "Invalid evidence version number."})
                    version = EvidenceVersion.objects.create(evidence=evidence, number=number, file=incoming, original_name=name, sha256=digest, size=len(raw), scan_status="pending", created_by=request.user)
                    created_files.append((version.file.storage, version.file.name))
                    version_map[old_id] = version
                    evidence.current_version = version
                evidence.save()
            import copy
            course_map={}
            for item in payload.get("courses", []):
                item = copy.deepcopy(item)
                refs = item.get("payload", {}).get("_supporting_evidence", {})
                for values in refs.values():
                    for reference in values:
                        old_evidence = str(reference.get("evidence_id"))
                        old_version = str(reference.get("version_id"))
                        if old_evidence not in evidence_map or old_version not in version_map or version_map[old_version].evidence_id != evidence_map[old_evidence].id:
                            raise ValidationError({"file": "A course evidence reference is invalid."})
                        reference["evidence_id"] = str(evidence_map[old_evidence].id)
                        reference["version_id"] = str(version_map[old_version].id)
                course_payload=item.get('payload',{})
                for exam in course_payload.get('examinations',[]):
                    exam['_restored_confidentiality']=exam.get('confidential',True);exam['confidential']=True
                    for reference in exam.get('evidence',[]):
                        old_evidence=str(reference.get('evidence_id'));old_version=str(reference.get('version_id'))
                        if old_evidence not in evidence_map or old_version not in version_map or version_map[old_version].evidence_id!=evidence_map[old_evidence].id:raise ValidationError({'file':'An examination evidence reference is invalid.'})
                        reference['evidence_id']=str(evidence_map[old_evidence].id);reference['version_id']=str(version_map[old_version].id)
                if course_payload.get('sources'):
                    course_payload['_restored_source_provenance']=course_payload.pop('sources');course_payload['sources']={}
                if course_payload.get('_workflow_provenance'):course_payload['_restored_workflow_provenance']=course_payload.pop('_workflow_provenance')
                for clo in course_payload.get('clos',[]):
                    for link in clo.get('plo_links',[]):
                        if link.get('source_revision'):link['original_source_revision']=link.pop('source_revision')
                for edition in course_payload.get('_source_editions',{}).values():
                    try:edition['payload']['evidence_versions']=[str(version_map[str(key)].id) for key in edition.get('payload',{}).get('evidence_versions',[])]
                    except KeyError as exc:raise ValidationError({'file':'An official source edition references evidence outside the backup.'}) from exc
                    edition['approval_status']='requires_destination_review'
                try:course_payload.setdefault('course_report',{})['improvement_action_ids']=[action_map[str(key)] for key in course_payload.get('course_report',{}).get('improvement_action_ids',[])]
                except KeyError as exc:raise ValidationError({'file':'A course improvement task reference is outside this backup.'}) from exc
                for source_ref in course_payload.get('_intake_sources',[]):
                    if str(source_ref.get('version_id')) in version_map:source_ref['version_id']=str(version_map[str(source_ref['version_id'])].id)
                    else:source_ref['unresolved_original_version']=source_ref.pop('version_id',None)
                restored_course=_restore_record(CourseSerializer, item, ["course_code", "title", "payload"], study, request)
                course_map[str(item['id'])]=str(restored_course.pk)
            for source_action, restored_action in action_pairs:
                try: restored_action.impact_evidence=[str(version_map[str(key)].id) for key in source_action.get('impact_evidence',[])]
                except KeyError as exc: raise ValidationError({'file':'Action impact evidence is outside this backup.'}) from exc
                restored_action.save(update_fields=['impact_evidence'])
            for original in payload.get('datasets',[]):
                item = copy.deepcopy(original)
                data = item.get('payload',{})
                try:
                    data['evidence_versions'] = [str(version_map[str(key)].id) for key in data.get('evidence_versions',[])]
                    if 'course_id' in data:
                        data['course_id'] = course_map[data['course_id']]
                        data['course_revision'] = 1
                except KeyError as exc:
                    raise ValidationError({'file':'A dataset references content outside the backup.'}) from exc
                _restore_record(DatasetSerializer,item,['kind','code','title','period','payload'],study,request)
            for link in payload.get("evidence_links", []):
                indicator = link.get("indicator_id")
                version = version_map.get(str(link.get("evidence_version")))
                if indicator not in mapping or version is None or link.get("requirement_id") not in {r["id"] for r in mapping[indicator][1].get("requirements", [])}:
                    raise ValidationError({"file": "Invalid restored evidence citation."})
                EvidenceLink.objects.create(study=study, indicator_id=indicator, requirement_id=link["requirement_id"], evidence_version=version)
            record = RestoreRecord.objects.create(study=study, source_manifest=manifest, source_payload=payload, created_by=request.user)
            audit(request.user, "study.restored", record, study, {"source_snapshot": manifest.get("snapshot_id"), "approval_imported": False})
    except Exception:
        for storage, name in created_files:
            storage.delete(name)
        raise
    from backend.apps.publishing.tasks import scan_restored_evidence
    try:
        scan_restored_evidence.apply_async(args=[[str(x.pk) for x in version_map.values()]], queue="celery", retry=False)
        queued = True
    except Exception:
        queued = False
    return study, record, queued
