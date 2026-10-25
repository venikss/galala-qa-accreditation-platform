from __future__ import annotations

import copy
import hashlib
import io
import json
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
import zipfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from docx import Document
from rest_framework.test import APIClient

from backend.apps.evidence.models import Evidence, EvidenceLink, EvidenceVersion
from backend.apps.frameworks.models import FrameworkVersion
from backend.apps.organizations.models import Faculty
from backend.apps.publishing.backup import restore_backup, validate_backup
from backend.apps.publishing.models import ExportJob
from backend.apps.publishing.tasks import build_artifact, canonical_bytes, render_export
from backend.apps.studies.models import IndicatorResponse, Study
from backend.apps.studies.services import build_snapshot
from backend.documents.errors import DocumentError
from backend.documents.selfstudy import generate_report, selected_payload


class PublishingTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.temp.name)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(self.temp.cleanup)
        self.user = get_user_model().objects.create_user(username="publisher", password="correct-horse-battery-staple", is_staff=True)
        self.faculty = Faculty.objects.create(name="Faculty Test", code="FT")
        self.catalog = {"id": "test-framework", "version": "test1", "type": "institutional", "standards": [
            {"id": "S1", "code": "1", "titleAr": "التخطيط", "indicators": [
                {"id": "I1", "code": "1.1", "titleAr": "الرسالة", "requirements": [{"id": "R1", "required": True}]},
                {"id": "I2", "code": "1.2", "titleAr": "الرؤية", "requirements": [{"id": "R2", "required": True}]},
            ]}]}
        self.framework = FrameworkVersion.objects.create(key="test-framework", type="institutional", version="test1", title="Test", catalog=self.catalog, source_hash="a"*64)
        self.study = Study.objects.create(title="دراسة الاختبار", faculty=self.faculty, academic_year="2026/2027", cycle="initial", framework=self.framework, created_by=self.user)
        self.raw = b"Reliable evidence contents"
        self.evidence = Evidence.objects.create(study=self.study, title="Approval", code="EV-1", created_by=self.user)
        self.version = EvidenceVersion.objects.create(evidence=self.evidence, number=1, file=SimpleUploadedFile("approval.txt", self.raw), original_name="approval.txt", size=len(self.raw), sha256=hashlib.sha256(self.raw).hexdigest(), scan_status="accepted", created_by=self.user)
        self.evidence.current_version = self.version
        self.evidence.save()
        for indicator, requirement in [("I1", "R1"), ("I2", "R2")]:
            EvidenceLink.objects.create(study=self.study, indicator_id=indicator, requirement_id=requirement, evidence_version=self.version)
            IndicatorResponse.objects.create(study=self.study, indicator_id=indicator, narrative=f"Narrative {indicator}", compliance="partial")
        self.snapshot = build_snapshot(self.study, self.user)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def job(self, **kwargs):
        return ExportJob.objects.create(study=self.study, snapshot=self.snapshot, created_by=self.user, kind="evidence-package", format="zip", **kwargs)

    def test_scoped_export_removes_unrelated_narratives_and_profile(self):
        payload = copy.deepcopy(self.snapshot.payload)
        payload["sections"] = [{"key": "profile", "content": "PRIVATE PROFILE"}]
        payload["courses"] = [{"id": "private-course"}]
        scoped = selected_payload(payload, "indicator", "I1")
        self.assertEqual([x["indicator_id"] for x in scoped["responses"]], ["I1"])
        self.assertEqual(scoped["sections"], [])
        self.assertEqual(scoped["courses"], [])
        self.assertEqual(len(scoped["evidence_links"]), 1)
        self.assertEqual(scoped["framework"]["indicatorCount"], 1)
        self.assertNotIn("PRIVATE PROFILE", json.dumps(scoped))

    def test_reused_evidence_is_nonempty_and_hashes_match_every_entry(self):
        content, manifest, _ = build_artifact(self.job())
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            evidence_paths = [path for path in archive.namelist() if path.startswith("evidence/")]
            self.assertEqual(len(evidence_paths), 1)
            self.assertEqual(archive.read(evidence_paths[0]), self.raw)
            study = json.loads(archive.read("study.json"))
            self.assertEqual(len(study["evidence_links"]), 2)
            for entry in manifest["files"]:
                raw = archive.read(entry["path"])
                self.assertEqual(entry["size"], len(raw))
                self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())

    def test_missing_file_fails_job_without_successful_artifact(self):
        self.version.file.storage.delete(self.version.file.name)
        job = self.job()
        render_export.run(str(job.id))
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "missing_evidence")
        self.assertFalse(job.artifact)

    def test_corrupt_file_fails_integrity_check(self):
        with self.version.file.open("wb") as stream:
            stream.write(b"Changed evidence")
        with self.assertRaises(DocumentError) as caught:
            build_artifact(self.job())
        self.assertEqual(caught.exception.code, "evidence_integrity_failed")

    def test_queued_job_completes_with_unicode_download_filename(self):
        job = self.job()
        render_export.run(str(job.id))
        job.refresh_from_db()
        self.assertEqual(job.status, "succeeded")
        response = self.client.get(f"/api/v1/exports/{job.id}/download/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("filename*=utf-8''", response["Content-Disposition"].lower())
        self.assertTrue(b"".join(response.streaming_content))
        attempts = job.attempts
        render_export.run(str(job.id))
        job.refresh_from_db()
        self.assertEqual(job.attempts, attempts)

    def test_approved_export_requires_current_approved_snapshot(self):
        response = self.client.post("/api/v1/exports/", {"study_id": str(self.study.id), "approved_only": True})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ExportJob.objects.exists())

    def test_unrelated_user_cannot_download_or_list_jobs(self):
        job = self.job()
        outsider = get_user_model().objects.create_user(username="outsider", password="random-test-password")
        self.client.force_authenticate(outsider)
        self.assertEqual(self.client.get(f"/api/v1/exports/{job.id}/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/exports/").json(), [])

    def test_broker_failure_preserves_request_for_recovery(self):
        with patch("backend.apps.publishing.tasks.render_export.apply_async", side_effect=ConnectionError("down")):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post("/api/v1/exports/", {"study_id": str(self.study.id), "kind": "evidence-package"})
        self.assertEqual(response.status_code, 202)
        job = ExportJob.objects.get()
        self.assertEqual(job.status, "queued")
        self.assertEqual(job.error_code, "broker_unavailable")

    def test_restore_round_trip_remaps_ids_and_discards_imported_approval(self):
        job = ExportJob.objects.create(study=self.study, snapshot=self.snapshot, created_by=self.user, kind="study-backup", format="zip")
        raw, manifest, _ = build_artifact(job)
        upload = SimpleUploadedFile("backup.zip", raw)
        with patch("backend.apps.publishing.tasks.scan_restored_evidence.apply_async"):
            restored, record, queued = restore_backup(upload, {"title": "Restored", "faculty": self.faculty.id, "academic_year": "2026/2027", "cycle": "restored"}, SimpleNamespace(user=self.user))
        self.assertNotEqual(restored.pk, self.study.pk)
        self.assertEqual(restored.status, "draft")
        self.assertEqual(restored.evidence_links.count(), 2)
        version = restored.evidence.get().versions.get()
        self.assertNotEqual(version.pk, self.version.pk)
        self.assertEqual(version.scan_status, "pending")
        with version.file.open("rb") as stream:
            self.assertEqual(stream.read(), self.raw)
        self.assertEqual(record.source_manifest["payload_sha256"], manifest["payload_sha256"])
        self.assertTrue(queued)
        self.assertFalse(restored.snapshots.filter(approved=True).exists())

    def test_restore_rebuilds_section_history_and_does_not_trust_exclusions(self):
        from backend.apps.selfstudy.models import StudySection
        from backend.apps.studies.models import Applicability
        StudySection.objects.create(study=self.study, key="profile", title="Profile", content="Verified institutional profile")
        Applicability.objects.create(study=self.study, indicator_id="I1", applicable=False, reason="Imported reviewer decision")
        snapshot = build_snapshot(self.study, self.user)
        job = ExportJob.objects.create(study=self.study, snapshot=snapshot, created_by=self.user, kind="study-backup", format="zip")
        raw, _, _ = build_artifact(job)
        with patch("backend.apps.publishing.tasks.scan_restored_evidence.apply_async"):
            restored, record, _ = restore_backup(SimpleUploadedFile("backup.zip", raw), {"title": "Restored", "faculty": self.faculty.id, "academic_year": "2026/2027", "cycle": "restored"}, SimpleNamespace(user=self.user))
        self.assertTrue(restored.applicability.get(indicator_id="I1").applicable)
        self.assertFalse(record.source_payload["applicability"][0]["applicable"])
        section = restored.sections.get()
        self.assertEqual(section.history.get().created_by, self.user)
        self.assertEqual(section.history.get().payload["content"], section.content)

    def test_backup_rejects_added_file_even_with_valid_original_checksums(self):
        job = ExportJob.objects.create(study=self.study, snapshot=self.snapshot, created_by=self.user, kind="study-backup", format="zip")
        content, _, _ = build_artifact(job)
        buffer = io.BytesIO(content)
        with zipfile.ZipFile(buffer, "a") as archive:
            archive.writestr("../../escape.txt", "intrusion")
        from rest_framework.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            validate_backup(SimpleUploadedFile("bad.zip", buffer.getvalue()))

    def test_report_uses_template_rules_without_template_sample_claims(self):
        content, template = generate_report(self.snapshot.payload)
        document = Document(io.BytesIO(content))
        self.assertEqual(round(document.sections[0].page_width.mm), 210)
        texts = "\n".join(p.text for p in document.paragraphs)
        self.assertIn("مسودة غير معتمدة", texts)
        self.assertNotIn("60%", texts)
        self.assertNotIn("80%", texts)
        self.assertEqual(template["max_pages"], 100)
        self.assertEqual(document.styles["Normal"].font.size.pt, 12)
        self.assertEqual(document.styles["Normal"].paragraph_format.line_spacing, 1.5)

    def test_course_package_uses_pinned_course_and_supporting_versions(self):
        from pathlib import Path
        from backend.apps.academics.models import CourseRecord
        payload = json.loads((Path(__file__).resolve().parents[3] / "sample-data/full-app-test.json").read_text())
        payload["_supporting_evidence"] = {"curriculum_vitae": [{"evidence_id": str(self.evidence.id), "version_id": str(self.version.id), "name": "approval.txt", "mime": "text/plain"}]}
        course = CourseRecord.objects.create(study=self.study, course_code="TEST101", title="Course Test", payload=payload)
        snapshot = build_snapshot(self.study, self.user)
        job = ExportJob.objects.create(study=self.study, snapshot=snapshot, created_by=self.user, kind="course-package", course_id=course.id, format="zip")
        content, manifest, _ = build_artifact(job)
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            paths = archive.namelist()
            self.assertEqual(sum(path.endswith("/") for path in paths), 13)
            self.assertEqual(sum(path.endswith(".docx") for path in paths), 6)
            support = next(path for path in paths if path.endswith("approval.txt"))
            self.assertEqual(archive.read(support), self.raw)
            for record in manifest["files"]:
                self.assertEqual(hashlib.sha256(archive.read(record["path"])).hexdigest(), record["sha256"])
        # Restore also remaps the persisted course's evidence references.
        backup_job = ExportJob.objects.create(study=self.study, snapshot=snapshot, created_by=self.user, kind="study-backup", format="zip")
        raw, _, _ = build_artifact(backup_job)
        with patch("backend.apps.publishing.tasks.scan_restored_evidence.apply_async"):
            restored, _, _ = restore_backup(SimpleUploadedFile("backup.zip", raw), {"title": "Course restore", "faculty": self.faculty.id, "academic_year": "2026/2027", "cycle": "course-restore"}, SimpleNamespace(user=self.user))
        ref = restored.courses.get().payload["_supporting_evidence"]["curriculum_vitae"][0]
        self.assertNotEqual(ref["version_id"], str(self.version.id))
        self.assertEqual(ref["evidence_id"], str(restored.evidence.get().id))
        self.assertEqual(restored.courses.get().history.count(), 1)

    def test_converter_absence_is_explicit_and_not_silently_omitted(self):
        from backend.documents.pdf import convert_to_pdf
        with patch.dict("os.environ", {"LIBREOFFICE_BINARY": ""}), patch("backend.documents.pdf.shutil.which", return_value=None):
            with self.assertRaises(DocumentError) as caught:
                convert_to_pdf(b"test")
        self.assertEqual(caught.exception.code, "pdf_converter_unavailable")

    def test_rejected_evidence_cannot_be_published(self):
        self.version.scan_status = "rejected"
        self.version.save(update_fields=["scan_status"])
        with self.assertRaises(DocumentError) as caught:
            build_artifact(self.job())
        self.assertEqual(caught.exception.code, "evidence_not_accepted")

    def test_download_blocks_artifact_changed_after_generation(self):
        job = self.job()
        render_export.run(str(job.id))
        job.refresh_from_db()
        with job.artifact.open("wb") as stream:
            stream.write(b"tampered generated artifact")
        response = self.client.get(f"/api/v1/exports/{job.id}/download/")
        self.assertEqual(response.status_code, 410)
        job.refresh_from_db()
        self.assertEqual(job.error_code, "artifact_integrity_failed")

    def test_source_template_change_invalidates_pinned_generation(self):
        from backend.documents.registry import source_registry
        payload = copy.deepcopy(self.snapshot.payload)
        payload["template_registry"] = source_registry()
        next(x for x in payload["template_registry"] if x["id"] == "institutional-self-study")["sha256"] = "0"*64
        with self.assertRaises(DocumentError) as caught:
            generate_report(payload)
        self.assertEqual(caught.exception.code, "template_integrity_failed")

    def test_full_faculty_scope_exports_postgraduate_standard_with_derived_template(self):
        payload=copy.deepcopy(self.snapshot.payload)
        payload['framework']['standards'].append({'id':'S11','code':'11','titleAr':'الدراسات العليا','indicators':[{'id':'I11','code':'11.1','titleAr':'برامج الدراسات العليا','requirements':[]}]})
        from backend.documents.registry import source_registry
        payload['template_registry']=source_registry()
        raw,template=generate_report(payload)
        self.assertEqual(template['id'],'institutional-self-study-full')
        self.assertIn('الدراسات العليا',' '.join(p.text for p in Document(io.BytesIO(raw)).paragraphs))
        _,review_template=generate_report(payload,kind='review')
        self.assertEqual(review_template['id'],'institutional-review-full')

    def test_restricted_faculty_template_still_rejects_unexcluded_postgraduate_content(self):
        payload=copy.deepcopy(self.snapshot.payload);payload['study']['profile']='faculty_without_postgraduate'
        payload['framework']['standards'].append({'id':'S11','code':'11','indicators':[]})
        with self.assertRaises(DocumentError) as caught:generate_report(payload)
        self.assertEqual(caught.exception.code,'template_scope_mismatch')

    def test_report_retains_action_owner_and_renders_readable_arabic_status(self):
        from backend.apps.improvement.models import ImprovementAction
        self.user.first_name='Mariam';self.user.last_name='Hassan';self.user.save()
        ImprovementAction.objects.create(study=self.study,title='Improve graduate tracking',owner=self.user,status='in_progress',created_by=self.user)
        snapshot=build_snapshot(self.study,self.user)
        self.assertEqual(snapshot.payload['actions'][0]['owner_name'],'Mariam Hassan')
        self.user.first_name='Changed';self.user.save()
        raw,_=generate_report(snapshot.payload)
        text=' '.join(cell.text for table in Document(io.BytesIO(raw)).tables for row in table.rows for cell in row.cells)
        self.assertIn('Mariam Hassan',text)
        self.assertIn('قيد التنفيذ',text)
        self.assertNotIn('in_progress',text)

    def test_pdf_page_budgets_use_actual_named_destinations(self):
        from pypdf import PdfWriter
        from backend.documents.pdf import validate_pdf
        writer = PdfWriter()
        for _ in range(7):
            writer.add_blank_page(width=595, height=842)
        writer.add_named_destination("galala_narrative_1_start", 0)
        writer.add_named_destination("galala_narrative_1_end", 5)
        output = io.BytesIO()
        writer.write(output)
        with self.assertRaises(DocumentError) as caught:
            validate_pdf(output.getvalue(), max_pages=100, standard_limits={"1": 5})
        self.assertEqual(caught.exception.code, "standard_page_limit_exceeded")
        validate_pdf(output.getvalue(), max_pages=100, standard_limits={"1": 6})

    def test_missing_page_markers_fail_closed(self):
        from pypdf import PdfWriter
        from backend.documents.pdf import validate_pdf
        writer = PdfWriter()
        writer.add_blank_page(width=595, height=842)
        output = io.BytesIO()
        writer.write(output)
        with self.assertRaises(DocumentError) as caught:
            validate_pdf(output.getvalue(), standard_limits={"1": 5})
        self.assertEqual(caught.exception.code, "page_budget_validation_unavailable")

    def test_writer_encoded_bookmark_destinations_enforce_page_budgets(self):
        from pypdf import PdfWriter
        from backend.documents.pdf import validate_pdf
        writer = PdfWriter()
        for _ in range(3): writer.add_blank_page(width=595, height=842)
        writer.add_named_destination('/galala5Fnarrative5F15Fstart', 0)
        writer.add_named_destination('/galala5Fnarrative5F15Fend', 2)
        output = io.BytesIO(); writer.write(output)
        validate_pdf(output.getvalue(), standard_limits={'1': 3})
        with self.assertRaises(DocumentError) as caught:
            validate_pdf(output.getvalue(), standard_limits={'1': 2})
        self.assertEqual(caught.exception.code, 'standard_page_limit_exceeded')


    def test_cancelled_job_cannot_be_processed_or_downloaded(self):
        job = self.job()
        response = self.client.post(f'/api/v1/exports/{job.id}/cancel/', {})
        self.assertEqual(response.status_code, 200)
        render_export.run(str(job.id))
        job.refresh_from_db()
        self.assertEqual(job.status, 'cancelled')
        self.assertEqual(job.attempts, 0)
        self.assertFalse(job.artifact)
        self.assertEqual(self.client.get(f'/api/v1/exports/{job.id}/download/').status_code, 409)

    def test_cancellation_during_render_discards_output(self):
        job = self.job()
        def cancel_during_render(_job):
            ExportJob.objects.filter(pk=job.id).update(status='cancelled', lease_token=None)
            return b'not-published', {}, 'zip'
        with patch('backend.apps.publishing.tasks.build_artifact', side_effect=cancel_during_render):
            render_export.run(str(job.id))
        job.refresh_from_db()
        self.assertEqual(job.status, 'cancelled')
        self.assertFalse(job.artifact)
