from __future__ import annotations

from datetime import timedelta
import hashlib
import io
import json
import logging
from pathlib import PurePosixPath
import uuid
import zipfile

from celery import shared_task
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from backend.apps.evidence.models import EvidenceVersion
from backend.apps.publishing.models import ExportJob
from backend.documents.errors import DocumentError
from backend.documents.pdf import convert_to_pdf,render_document
from backend.documents.contents import contents_fields
from backend.documents.selfstudy import RENDERER_VERSION, generate_register, generate_report, selected_payload

logger = logging.getLogger(__name__)
MAX_PACKAGE_BYTES = 100 * 1024 * 1024
MAX_FILE_BYTES = 25 * 1024 * 1024


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")


def safe_filename(value):
    return (str(value).replace("\\", "/").split("/")[-1].replace("\x00", "").replace("\r", "").replace("\n", "")[:180] or "evidence.bin")


def read_evidence(payload, study_id, workspace_id=None):
    """Read each pinned blob once and verify actual bytes, not browser metadata."""
    contents = {}
    total = 0
    for evidence in payload.get("evidence", []):
        for pinned in evidence.get("versions", []):
            key = str(pinned["id"])
            version = EvidenceVersion.objects.filter(pk=key, **({'evidence__workspace_id':workspace_id} if workspace_id else {'evidence__study_id':study_id})).first()
            if version is None:
                raise DocumentError("missing_evidence", f"Evidence version {key} does not exist in this study.")
            if version.scan_status != "accepted" or pinned.get("scan_status") != "accepted":
                raise DocumentError("evidence_not_accepted", f"Evidence version {key} has not passed scanning.")
            try:
                with version.file.open("rb") as stream:
                    content = stream.read(MAX_FILE_BYTES + 1)
            except (OSError, FileNotFoundError) as exc:
                raise DocumentError("missing_evidence", f"Evidence version {key} is missing from storage.") from exc
            if not content:
                raise DocumentError("empty_evidence", f"Evidence version {key} is empty.")
            if len(content) > MAX_FILE_BYTES:
                raise DocumentError("evidence_too_large", "An evidence file exceeds the permitted size.")
            digest = hashlib.sha256(content).hexdigest()
            if digest != pinned["sha256"] or len(content) != pinned["size"] or digest != version.sha256:
                raise DocumentError("evidence_integrity_failed", f"Evidence version {key} does not match its frozen checksum.")
            total += len(content)
            if total > MAX_PACKAGE_BYTES:
                raise DocumentError("package_too_large", "The evidence package exceeds its total size limit.")
            contents[key] = content
    for link in payload.get("evidence_links", []):
        if str(link["evidence_version"]) not in contents:
            raise DocumentError("missing_evidence", "A cited evidence version is absent from the frozen study.")
    return contents


def build_artifact(job):
    source = job.frozen_snapshot.payload
    if hashlib.sha256(canonical_bytes(source)).hexdigest() != job.frozen_snapshot.content_hash:
        raise DocumentError("snapshot_integrity_failed", "The frozen study does not match its recorded checksum.")
    if job.course_id:
        from backend.documents.course import course_artifact
        return course_artifact(job)
    payload = source if job.kind == "study-backup" else selected_payload(source, job.scope, job.selection_id)
    approval = {"approved": bool(job.frozen_snapshot.approved), "snapshot_id": str(job.frozen_snapshot.pk),
                "recorded_by": str(job.frozen_snapshot.created_by_id),
                "recorded_at": job.frozen_snapshot.created_at.isoformat()}
    if job.kind != "study-backup":
        payload["approval"] = approval
    blobs = read_evidence(payload, job.study_id)
    manifest = {"schema": "galala-study-backup/v1" if job.kind == "study-backup" else "galala-dossier/v1",
                "snapshot_id": str(job.frozen_snapshot.pk), "source_snapshot_sha256": job.frozen_snapshot.content_hash,
                "payload_sha256": hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                "study_revision": job.frozen_snapshot.revision, "approved": bool(job.frozen_snapshot.approved),
                "scope": job.scope, "selection_id": job.selection_id, "renderer_version": RENDERER_VERSION,
                "approval": approval,
                "files": []}
    if payload.get('data_provenance'):manifest['data_provenance']=payload['data_provenance']
    entries = {"study.json": canonical_bytes(payload)}
    if job.kind != "study-backup":
        entries["evidence-register.docx"] = generate_register(payload)
    if job.kind not in {"study-backup", "evidence-package"}:
        if job.kind in ('program-specification','program-report','qualification-description'):
            from backend.documents.program import generate_program_document
            report, template = generate_program_document(payload,job.kind,approved=job.frozen_snapshot.approved,dataset_id=job.dataset_id)
        else:
            report, template = generate_report(payload, kind=job.kind, approved=job.frozen_snapshot.approved)
        manifest["template"] = template
        manifest["render_validation"] = "not_performed"
        entries["report.docx"] = report
        if job.format == "zip" and job.kind == "self-study":
            review,review_template=generate_report(payload,kind="review",approved=job.frozen_snapshot.approved)
            review,review_pdf,review_pages=render_document(review,max_pages=review_template.get("max_pages"),standard_limits={str(st["code"]):review_template.get("standard_narrative_max_pages",{}).get(str(st["code"])) for st in payload["framework"]["standards"] if review_template.get("standard_narrative_max_pages",{}).get(str(st["code"])) is not None})
            entries["review.docx"],entries["review.pdf"]=review,review_pdf
            manifest["review_pagination"]=review_pages
        standard_limits = {str(item.get("code")): template.get("standard_narrative_max_pages", {}).get(str(item.get("code"))) for item in payload["framework"].get("standards", [])}
        standard_limits = {code: limit for code, limit in standard_limits.items() if limit is not None}
        if job.format in {"pdf", "zip"} or job.approved_only or standard_limits or contents_fields(report):
            report,pdf,pagination = render_document(report, max_pages=template.get("max_pages"), standard_limits=standard_limits)
            entries["report.docx"]=report
            manifest["pagination"]=pagination
            entries["report.pdf"] = pdf
            manifest["render_validation"] = "pdf_conversion_and_page_budgets"
            manifest["validated_standard_limits"] = standard_limits
        if job.format == "docx":
            manifest["files"] = [{"path": "report.docx", "size": len(report), "sha256": hashlib.sha256(report).hexdigest()}]
            return report, manifest, "docx"
        if job.format == "pdf":
            manifest["files"] = [{"path": "report.pdf", "size": len(entries["report.pdf"]), "sha256": hashlib.sha256(entries["report.pdf"]).hexdigest()}]
            return entries["report.pdf"], manifest, "pdf"
    # Physical files are deduplicated, every citation stays in study.json.
    for evidence in payload.get("evidence", []):
        for version in evidence.get("versions", []):
            key = str(version["id"])
            entries[f"evidence/{key}/{safe_filename(version['original_name'])}"] = blobs[key]
    if sum(len(value) for value in entries.values()) > MAX_PACKAGE_BYTES:
        raise DocumentError("package_too_large", "The complete generated package exceeds its total size limit.")
    for path, content in entries.items():
        manifest["files"].append({"path": path, "size": len(content), "sha256": hashlib.sha256(content).hexdigest()})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, content in entries.items():
            archive.writestr(path, content)
        archive.writestr("manifest.json", canonical_bytes(manifest))
    return buffer.getvalue(), manifest, "zip"


def dispatch_export(job_id):
    """Broker publication is best effort; queued DB records survive an outage."""
    try:
        render_export.apply_async(args=[str(job_id)], queue="documents", retry=False)
    except Exception:
        logger.warning("Export broker publication failed for %s", job_id)
        ExportJob.objects.filter(pk=job_id, status="queued").update(error_code="broker_unavailable", error_message="The document queue is unavailable. The saved request will be retried by recovery.")
        return False
    ExportJob.objects.filter(pk=job_id, status="queued").update(dispatched_at=timezone.now(), error_code="", error_message="")
    return True


@shared_task(name="backend.apps.publishing.tasks.render_export", acks_late=True, reject_on_worker_lost=True, time_limit=180, soft_time_limit=150)
def render_export(job_id):
    token = uuid.uuid4()
    with transaction.atomic():
        job = ExportJob.objects.select_for_update().get(pk=job_id)
        if job.status != "queued":
            return
        job.status, job.progress, job.lease_token = "running", 10, token
        job.started_at = timezone.now()
        job.lease_expires_at = timezone.now() + timedelta(minutes=5)
        job.attempts += 1
        job.error_code = job.error_message = ""
        job.save()
    stored_name = None
    try:
        job = ExportJob.objects.select_related("snapshot", "study").get(pk=job_id)
        content, manifest, extension = build_artifact(job)
        if not content or len(content) > MAX_PACKAGE_BYTES:
            raise DocumentError("artifact_too_large", "The generated artifact exceeds the output limit.")
        filename = f"{safe_filename(job.frozen_snapshot.payload.get('study',job.frozen_snapshot.payload.get('record',{})).get('title') or 'Galala')[:120]}-{job.frozen_snapshot.revision}.{extension}"
        storage = job.artifact.storage
        stored_name = storage.save(f"exports/{job.id}/{uuid.uuid4().hex}.{extension}", ContentFile(content))
        with transaction.atomic():
            current = ExportJob.objects.select_for_update().get(pk=job_id)
            if current.lease_token != token or current.status != "running":
                storage.delete(stored_name)
                return
            current.artifact.name = stored_name
            current.filename, current.manifest = filename, manifest
            current.artifact_sha256 = hashlib.sha256(content).hexdigest()
            current.artifact_size = len(content)
            current.status, current.progress, current.finished_at = "succeeded", 100, timezone.now()
            current.lease_expires_at = None
            current.save()
            from backend.apps.identity.notifications import export_notification
            export_notification(current)
    except Exception as exc:
        if stored_name:
            job.artifact.storage.delete(stored_name)
        code = exc.code if isinstance(exc, DocumentError) else "generation_failed"
        message = str(exc) if isinstance(exc, DocumentError) else "Document generation failed. Review the worker logs and retry."
        logger.exception("Export generation failed for %s", job_id)
        changed=ExportJob.objects.filter(pk=job_id,lease_token=token).exclude(status='cancelled').update(status='failed',error_code=code,error_message=message,finished_at=timezone.now(),lease_expires_at=None)
        if changed:
            from backend.apps.identity.notifications import export_notification
            export_notification(ExportJob.objects.select_related('study','workspace','created_by').get(pk=job_id))


def recover_pending_exports(limit=100):
    now = timezone.now()
    ExportJob.objects.filter(status="running", lease_expires_at__lt=now).update(status="queued", lease_token=None, lease_expires_at=None, error_code="worker_interrupted", error_message="The interrupted job has been queued again.")
    jobs = ExportJob.objects.filter(status="queued")
    from django.db.models import Q
    ids = list(jobs.filter(Q(dispatched_at__isnull=True) | Q(dispatched_at__lt=now-timedelta(seconds=60))).values_list("id", flat=True)[:limit])
    return sum(dispatch_export(str(pk)) for pk in ids)


@shared_task(name="backend.apps.publishing.tasks.recover_exports")
def recover_exports():
    return recover_pending_exports()


@shared_task(name="backend.apps.publishing.tasks.scan_restored_evidence", acks_late=True)
def scan_restored_evidence(version_ids):
    from backend.apps.evidence.tasks import scan_evidence
    for key in version_ids:
        scan_evidence.apply_async(args=[str(key)], queue="celery", retry=False)
