"""Course assignment access regressions from the supplied access-change brief.

All users, courses, files, and artifacts are synthetic and use the isolated test
DB and temporary media from WorkflowFixture. No runtime data or services are used.
"""
import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile

from backend.apps.academics.models import AcademicDataset, CourseRecord, CourseRevision
from backend.apps.evidence.models import Evidence, EvidenceVersion
from backend.apps.organizations.models import Faculty, Membership, Program
from backend.apps.publishing.models import ExportJob, GeneratedEvidence
from backend.apps.records.models import (
    CourseExamination, ExaminationRevision, RecordSnapshot, RecordWorkspace,
)
from backend.apps.records.revisions import capture_revision
from backend.apps.records.test_collection import WorkflowFixture


class CourseAssignmentAccessTests(WorkflowFixture):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        User = get_user_model()
        cls.second = User.objects.create_user(username='course-second-author')
        cls.coordinator = User.objects.create_user(username='course-program-director')
        cls.manager = User.objects.create_user(username='course-faculty-manager')
        cls.platform_admin = User.objects.create_user(username='course-platform-admin', is_staff=True)
        Membership.objects.create(user=cls.second, faculty=cls.faculty, program=cls.program, role='author')
        Membership.objects.create(user=cls.coordinator, faculty=cls.faculty, program=cls.program, role='program_admin')
        Membership.objects.create(user=cls.manager, faculty=cls.faculty, program=None, role='faculty_admin')
        cls.external_faculty = Faculty.objects.create(name='Synthetic external faculty', code='EXT')
        cls.external_program = Program.objects.create(faculty=cls.external_faculty, name='External program', code='EXTP')
        cls.external_workspace = RecordWorkspace.objects.create(
            faculty=cls.external_faculty, program=cls.external_program,
            academic_year='2026', semester='fall', created_by=cls.platform_admin,
        )

    def setUp(self):
        super().setUp()
        self.course = self.make_course('ACCESS101')
        self.url = f'/api/v1/courses/{self.course.pk}/'

    def make_course(self, code, *, creator=None, assignee=None, workspace=None):
        scope = workspace or self.workspace
        payload = json.loads((Path(__file__).resolve().parents[3] / 'sample-data/full-app-test.json').read_text())
        payload['course_info'].update(
            course_code=code, course_name=f'Synthetic {code}',
            academic_year=scope.academic_year, semester=scope.semester.title(),
        )
        course = CourseRecord.objects.create(
            workspace=scope, course_code=code, title=f'Synthetic {code}', payload=payload,
            created_by=creator or self.coordinator, assigned_to=assignee or self.author,
        )
        CourseRevision.objects.create(course=course, number=1, payload=payload, created_by=course.created_by)
        capture_revision(course, course.created_by)
        return course

    def as_user(self, user):
        self.client.force_authenticate(user)

    def assert_denied(self, response):
        self.assertIn(response.status_code, (403, 404), getattr(response, 'data', None))

    def ids(self, response):
        self.assertEqual(response.status_code, 200, getattr(response, 'data', None))
        return {row['id'] for row in response.json()}

    def attach(self, course, *, code='ACCESS-FILE', filename='synthetic.txt'):
        raw = b'SYNTHETIC COURSE ACCESS TEST ONLY'
        asset = Evidence.objects.create(
            workspace=course.workspace, title='Synthetic course attachment', code=code,
            created_by=self.coordinator,
        )
        version = EvidenceVersion.objects.create(
            evidence=asset, number=1, file=SimpleUploadedFile(filename, raw),
            original_name=filename, size=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
            scan_status='accepted', created_by=self.coordinator,
        )
        asset.current_version = version
        asset.save()
        capture_revision(asset, self.coordinator)
        payload = copy.deepcopy(course.payload)
        payload['_supporting_evidence'] = {'curriculum_vitae': [{
            'evidence_id': str(asset.pk), 'version_id': str(version.pk),
            'name': filename, 'mime': 'text/plain',
        }]}
        course.payload = payload
        course.save(update_fields=['payload'])
        return asset, version

    def export_job(self, course, *, succeeded=True, generated=False):
        snapshot = RecordSnapshot.objects.create(
            workspace=course.workspace, revision=course.revision,
            payload={'courses': [{
                'id': str(course.pk), 'course_code': course.course_code,
                'title': course.title, 'revision': course.revision, 'payload': course.payload,
            }], 'evidence': []}, content_hash='a' * 64, created_by=self.coordinator,
        )
        job = ExportJob.objects.create(
            workspace=course.workspace, record_snapshot=snapshot, course_id=course.pk,
            created_by=self.coordinator, scope='course', kind='course-spec', format='docx',
            status='succeeded' if succeeded else 'queued', filename='synthetic-course.docx',
        )
        if succeeded:
            raw = b'SYNTHETIC EXPORTED COURSE DOCUMENT'
            job.artifact.save('synthetic-course.docx', ContentFile(raw), save=False)
            job.artifact_size = len(raw)
            job.artifact_sha256 = hashlib.sha256(raw).hexdigest()
            job.save()
        if generated:
            asset, version = self.attach(course, code=f'GEN-{job.pk}')
            # Generated evidence is restricted by frozen provenance even after the
            # live supporting-reference relationship is removed.
            course.payload = {**course.payload, '_supporting_evidence': {}}
            course.save(update_fields=['payload'])
            GeneratedEvidence.objects.create(
                job=job, evidence=asset, created_by=self.coordinator,
                source={'course_id': str(course.pk), 'export_job': str(job.pk)},
            )
            return job, asset, version
        return job

    def test_author_lists_only_assigned_or_created_courses_with_all_list_filters(self):
        mine = self.make_course('MINE101', creator=self.second, assignee=self.author)
        assigned = self.make_course('ASSIGNED101', assignee=self.second)
        self.as_user(self.second)
        for query in ('', f'?workspace={self.workspace.pk}', f'?program={self.program.pk}', '?mine=true', '?stage=specification:draft'):
            with self.subTest(query=query):
                ids = self.ids(self.client.get('/api/v1/courses/' + query))
                self.assertNotIn(str(self.course.pk), ids)
                self.assertIn(str(mine.pk), ids)
                self.assertIn(str(assigned.pk), ids)

    def test_unassigned_author_cannot_read_direct_course_or_history_or_workflow(self):
        self.as_user(self.second)
        for suffix in ('', 'history/', 'workflow/', 'alignment/', 'examinations/', 'examination-history/'):
            with self.subTest(suffix=suffix):
                self.assert_denied(self.client.get(self.url + suffix))

    def test_unassigned_author_cannot_patch_delete_submit_validate_or_comment(self):
        self.as_user(self.second)
        self.assert_denied(self.client.patch(self.url, {'title': 'Forbidden'}, HTTP_IF_MATCH='1'))
        self.assert_denied(self.client.delete(self.url, HTTP_IF_MATCH='1'))
        for suffix, body in (
            ('submit-record/', {}), ('stage-submit/', {'stage': 'specification'}),
            ('validate/', {'milestone': 'specification'}),
            ('workflow-comment/', {'section': 'course_info', 'text': 'Forbidden'}),
        ):
            with self.subTest(suffix=suffix):
                self.assert_denied(self.client.post(self.url + suffix, body, format='json', HTTP_IF_MATCH='1'))
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, 'Synthetic ACCESS101')
        self.assertIsNone(self.course.submitted_revision)
        self.assertFalse(self.course.workflow_comments.exists())

    def test_assigned_author_can_read_edit_and_submit_current_course(self):
        self.as_user(self.author)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        result = self.client.patch(self.url, {'title': 'Permitted author edit'}, HTTP_IF_MATCH='1')
        self.assertEqual(result.status_code, 200, result.data)
        result = self.client.post(self.url + 'submit-record/', {}, HTTP_IF_MATCH='2')
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.json()['submitted_revision'], 2)
        self.assertFalse(result.json()['permissions']['approve'])

    def test_author_creation_remains_available_and_creator_access_survives_reassignment(self):
        self.as_user(self.author)
        row = self.create_course()
        course = CourseRecord.objects.get(pk=row['id'])
        self.as_user(self.coordinator)
        response = self.client.post(
            f'/api/v1/courses/{course.pk}/assignment/',
            {'assigned_to': str(self.second.pk), 'assignment_revision': 1},
            format='json', HTTP_IF_MATCH='1',
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.as_user(self.author)
        self.assertIn(str(course.pk), self.ids(self.client.get('/api/v1/courses/')))
        result = self.client.patch(f'/api/v1/courses/{course.pk}/', {'title': 'Creator retains access'}, HTTP_IF_MATCH='1')
        self.assertEqual(result.status_code, 200, result.data)

    def test_reassignment_revokes_former_assignee_even_if_they_edited_a_revision(self):
        self.as_user(self.author)
        changed = self.client.patch(self.url, {'title': 'Authored before reassignment'}, HTTP_IF_MATCH='1')
        self.assertEqual(changed.status_code, 200, changed.data)
        self.as_user(self.coordinator)
        moved = self.client.post(self.url + 'assignment/', {
            'assigned_to': str(self.second.pk), 'assignment_revision': 1,
        }, format='json', HTTP_IF_MATCH='2')
        self.assertEqual(moved.status_code, 200, moved.data)
        self.as_user(self.author)
        self.assertNotIn(str(self.course.pk), self.ids(self.client.get('/api/v1/courses/')))
        self.assert_denied(self.client.get(self.url))
        self.assert_denied(self.client.patch(self.url, {'title': 'Old assignee edit'}, HTTP_IF_MATCH='2'))
        self.as_user(self.second)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        updated = self.client.patch(self.url, {'title': 'New assignee edit'}, HTTP_IF_MATCH='2')
        self.assertEqual(updated.status_code, 200, updated.data)

    def test_author_cannot_assign_themselves_to_hidden_course(self):
        self.as_user(self.second)
        response = self.client.post(self.url + 'assignment/', {
            'assigned_to': str(self.second.pk), 'assignment_revision': 1,
        }, format='json', HTTP_IF_MATCH='1')
        self.assert_denied(response)
        self.course.refresh_from_db()
        self.assertEqual(self.course.assigned_to_id, self.author.pk)

    def test_admin_read_and_write_remains_broad_inside_scope(self):
        for user in (self.coordinator, self.manager, self.platform_admin):
            with self.subTest(user=user.username):
                self.as_user(user)
                self.assertIn(str(self.course.pk), self.ids(self.client.get('/api/v1/courses/')))
                result = self.client.get(self.url)
                self.assertEqual(result.status_code, 200, result.data)
                self.assertTrue(result.json()['permissions']['write'])
                self.course.refresh_from_db()
                response = self.client.patch(self.url, {'title': user.username}, HTTP_IF_MATCH=str(self.course.revision))
                self.assertEqual(response.status_code, 200, response.data)

    def test_reviewer_and_viewer_keep_broad_read_but_not_course_edit_or_submit(self):
        for user in (self.reviewer, self.viewer):
            with self.subTest(user=user.username):
                self.as_user(user)
                self.assertIn(str(self.course.pk), self.ids(self.client.get('/api/v1/courses/')))
                result = self.client.get(self.url)
                self.assertEqual(result.status_code, 200, result.data)
                self.assertFalse(result.json()['permissions']['write'])
                self.assert_denied(self.client.patch(self.url, {'title': 'Forbidden'}, HTTP_IF_MATCH='1'))
                self.assert_denied(self.client.post(self.url + 'submit-record/', {}, HTTP_IF_MATCH='1'))

    def test_reviewer_can_independently_approve_course_not_assigned_to_them(self):
        self.as_user(self.author)
        response = self.client.post(self.url + 'submit-record/', {}, HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.as_user(self.reviewer)
        response = self.client.post(self.url + 'review-record/', {}, HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.json()['approved_revision'], 1)

    def test_mixed_author_administrator_membership_grants_broader_course_write(self):
        Membership.objects.create(user=self.second, faculty=self.faculty, program=self.program, role='program_admin')
        self.as_user(self.second)
        result = self.client.get(self.url)
        self.assertEqual(result.status_code, 200, result.data)
        self.assertTrue(result.json()['permissions']['write'])
        response = self.client.patch(self.url, {'title': 'Coordinator edit'}, HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)

    def test_author_with_read_only_role_retains_broad_read_without_broader_write(self):
        for role in ('reviewer', 'viewer'):
            with self.subTest(role=role):
                membership = Membership.objects.create(user=self.second, faculty=self.faculty, program=self.program, role=role)
                self.as_user(self.second)
                result = self.client.get(self.url)
                self.assertEqual(result.status_code, 200, result.data)
                self.assertFalse(result.json()['permissions']['write'])
                self.assert_denied(self.client.patch(self.url, {'title': 'Unassigned edit'}, HTTP_IF_MATCH='1'))
                self.assert_denied(self.client.post(self.url + 'submit-record/', {}, HTTP_IF_MATCH='1'))
                membership.delete()

    def test_creator_and_assignment_exceptions_do_not_cross_membership_scope(self):
        foreign = self.make_course('EXTERNAL101', creator=self.second, assignee=self.second, workspace=self.external_workspace)
        self.as_user(self.second)
        self.assertNotIn(str(foreign.pk), self.ids(self.client.get('/api/v1/courses/')))
        self.assert_denied(self.client.get(f'/api/v1/courses/{foreign.pk}/'))
        self.assert_denied(self.client.patch(f'/api/v1/courses/{foreign.pk}/', {'title': 'Wrong faculty'}, HTTP_IF_MATCH='1'))
        self.as_user(self.coordinator)
        self.assert_denied(self.client.get(f'/api/v1/courses/{foreign.pk}/'))
        self.as_user(self.platform_admin)
        self.assertEqual(self.client.get(f'/api/v1/courses/{foreign.pk}/').status_code, 200)

    def test_course_rule_does_not_restrict_unrelated_datasets_or_standalone_evidence(self):
        dataset = AcademicDataset.objects.create(
            workspace=self.workspace, kind='profile', code='PROFILE', title='Synthetic shared profile',
            period='2026', payload={'source': 'Synthetic source', 'mission': 'Synthetic mission'}, created_by=self.author,
        )
        asset, _ = self.accepted_evidence()
        self.as_user(self.second)
        self.assertEqual(self.client.get(f'/api/v1/datasets/{dataset.pk}/').status_code, 200)
        response = self.client.patch(f'/api/v1/datasets/{dataset.pk}/', {'title': 'Still scoped academic data'}, HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.client.get(f'/api/v1/evidence/{asset.pk}/').status_code, 200)

    def test_unassigned_author_cannot_inspect_download_or_change_course_attachment(self):
        asset, version = self.attach(self.course)
        self.as_user(self.second)
        self.assertNotIn(str(asset.pk), self.ids(self.client.get('/api/v1/evidence/')))
        base = f'/api/v1/evidence/{asset.pk}/'
        for suffix in ('', 'history/', f'download/?version={version.pk}'):
            with self.subTest(suffix=suffix):
                self.assert_denied(self.client.get(base + suffix))
        self.assert_denied(self.client.patch(base, {'title': 'Forbidden file metadata'}, HTTP_IF_MATCH='1'))
        self.assert_denied(self.client.post(base + 'versions/', {'file': SimpleUploadedFile('replacement.txt', b'Synthetic replacement')}, format='multipart'))
        self.assert_denied(self.client.post(base + 'rescan/', {'version': str(version.pk)}))
        asset.refresh_from_db()
        self.assertEqual(asset.title, 'Synthetic course attachment')
        self.assertEqual(asset.versions.count(), 1)

    def test_assigned_author_and_broad_read_roles_can_read_course_attachment(self):
        asset, version = self.attach(self.course)
        for user in (self.author, self.reviewer, self.viewer, self.coordinator, self.manager):
            with self.subTest(user=user.username):
                self.as_user(user)
                self.assertIn(str(asset.pk), self.ids(self.client.get('/api/v1/evidence/')))
                self.assertEqual(self.client.get(f'/api/v1/evidence/{asset.pk}/').status_code, 200)
                response = self.client.get(f'/api/v1/evidence/{asset.pk}/download/?version={version.pk}')
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_reassignment_moves_attachment_access_with_course(self):
        asset, _ = self.attach(self.course)
        self.as_user(self.coordinator)
        response = self.client.post(self.url + 'assignment/', {'assigned_to': str(self.second.pk), 'assignment_revision': 1}, format='json', HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.as_user(self.author)
        self.assert_denied(self.client.get(f'/api/v1/evidence/{asset.pk}/'))
        self.as_user(self.second)
        self.assertEqual(self.client.get(f'/api/v1/evidence/{asset.pk}/').status_code, 200)

    def test_unassigned_author_cannot_use_examination_read_write_or_review_routes(self):
        exam = CourseExamination.objects.create(
            course=self.course, external_id='synthetic-exam', created_by=self.coordinator,
            payload={'id': 'synthetic-exam', 'title': 'Synthetic confidential exam', 'confidential': True, 'questions': []},
        )
        ExaminationRevision.objects.create(examination=exam, number=1, payload=exam.payload, created_by=self.coordinator)
        self.as_user(self.second)
        self.assert_denied(self.client.get(self.url + 'examinations/'))
        self.assert_denied(self.client.get(self.url + 'examination-history/'))
        self.assert_denied(self.client.post(self.url + 'examinations/', {'examination': exam.payload}, format='json', HTTP_IF_MATCH='1'))
        self.assert_denied(self.client.post(self.url + 'examination-review/', {'examination_id': str(exam.pk), 'operation': 'submit'}, format='json', HTTP_IF_MATCH='1'))

    def test_examination_history_hides_inaccessible_offering_ids_even_without_exams(self):
        current = self.make_course('HISTORY101', assignee=self.second)
        previous_workspace = RecordWorkspace.objects.create(
            faculty=self.faculty, program=self.program, academic_year='2025', semester='fall', created_by=self.coordinator,
        )
        hidden = self.make_course('HISTORY101', workspace=previous_workspace)
        self.as_user(self.second)
        response = self.client.get(f'/api/v1/courses/{current.pk}/examination-history/')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertNotIn(str(hidden.pk), {row['course_id'] for row in response.json()['offerings']})
        self.as_user(self.reviewer)
        response = self.client.get(f'/api/v1/courses/{current.pk}/examination-history/')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn(str(hidden.pk), {row['course_id'] for row in response.json()['offerings']})

    def test_unassigned_author_cannot_queue_any_course_export_kind(self):
        self.as_user(self.second)
        before = ExportJob.objects.count()
        for kind in ('course-spec', 'course-report', 'course-matrix', 'teaching-matrix', 'assessment-matrix', 'blueprint-written', 'course-package'):
            with self.subTest(kind=kind), patch('backend.apps.publishing.tasks.dispatch_export'):
                response = self.client.post('/api/v1/exports/', {
                    'workspace_id': str(self.workspace.pk), 'course_id': str(self.course.pk), 'scope': 'course',
                    'kind': kind, 'format': 'zip' if kind == 'course-package' else 'docx',
                }, format='json')
                self.assert_denied(response)
        self.assertEqual(ExportJob.objects.count(), before)

    def test_unassigned_author_cannot_list_retrieve_download_cancel_or_register_export(self):
        job = self.export_job(self.course)
        queued = self.export_job(self.course, succeeded=False)
        self.as_user(self.second)
        self.assertNotIn(str(job.pk), self.ids(self.client.get('/api/v1/exports/')))
        self.assertNotIn(str(job.pk), self.ids(self.client.get(f'/api/v1/exports/?workspace_id={self.workspace.pk}')))
        for suffix in ('', 'download/'):
            self.assert_denied(self.client.get(f'/api/v1/exports/{job.pk}/{suffix}'))
        self.assert_denied(self.client.post(f'/api/v1/exports/{job.pk}/evidence/', {}))
        self.assert_denied(self.client.post(f'/api/v1/exports/{queued.pk}/cancel/', {}))
        queued.refresh_from_db()
        self.assertEqual(queued.status, 'queued')

    def test_assigned_author_and_broad_read_roles_can_download_nonconfidential_export(self):
        job = self.export_job(self.course)
        for user in (self.author, self.reviewer, self.viewer, self.coordinator, self.manager):
            with self.subTest(user=user.username):
                self.as_user(user)
                self.assertIn(str(job.pk), self.ids(self.client.get('/api/v1/exports/')))
                self.assertEqual(self.client.get(f'/api/v1/exports/{job.pk}/').status_code, 200)
                response = self.client.get(f'/api/v1/exports/{job.pk}/download/')
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_generated_evidence_follows_frozen_course_provenance_not_only_live_attachment_links(self):
        job, asset, version = self.export_job(self.course, generated=True)
        self.as_user(self.second)
        self.assertNotIn(str(asset.pk), self.ids(self.client.get('/api/v1/evidence/')))
        self.assert_denied(self.client.get(f'/api/v1/evidence/{asset.pk}/'))
        self.assert_denied(self.client.get(f'/api/v1/evidence/{asset.pk}/download/?version={version.pk}'))
        self.as_user(self.author)
        self.assertEqual(self.client.get(f'/api/v1/evidence/{asset.pk}/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/v1/exports/{job.pk}/').status_code, 200)

    def test_removed_attachment_stays_protected_when_course_history_cites_it(self):
        asset, _ = self.attach(self.course)
        self.course.history.filter(number=1).update(payload=self.course.payload)
        self.course.payload = {**self.course.payload, '_supporting_evidence': {}}
        self.course.save(update_fields=['payload'])
        self.as_user(self.second)
        self.assert_denied(self.client.get(f'/api/v1/evidence/{asset.pk}/'))

    def test_broad_read_membership_does_not_grant_attachment_write(self):
        asset, _ = self.attach(self.course)
        Membership.objects.create(user=self.second, faculty=self.faculty, program=self.program, role='viewer')
        self.as_user(self.second)
        response = self.client.get(f'/api/v1/evidence/{asset.pk}/')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(response.json()['permissions']['write'])
        self.assert_denied(self.client.patch(f'/api/v1/evidence/{asset.pk}/', {'title': 'Forbidden'}, HTTP_IF_MATCH='1'))

    def test_legacy_export_envelope_still_checks_explicit_course_id(self):
        job = self.export_job(self.course)
        job.record_snapshot.payload = {'courses': []}
        # Immutable rows are never modified in normal flows. This fixture models
        # a historical envelope without embedded course rows.
        RecordSnapshot.objects.filter(pk=job.record_snapshot_id).update(payload={'courses': []})
        self.as_user(self.second)
        self.assert_denied(self.client.get(f'/api/v1/exports/{job.pk}/'))

    def test_course_source_preview_cannot_read_another_doctors_attachment(self):
        asset, version = self.attach(self.course, filename='synthetic.docx')
        self.as_user(self.second)
        with patch('backend.apps.records.tasks.dispatch_document_intake'):
            response = self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-preview/', {
                'kind': 'course_specification', 'evidence_version': str(version.pk),
            }, format='json')
        self.assert_denied(response)

    def test_selected_read_only_course_follows_original_assignment(self):
        self.as_user(self.author)
        response = self.client.post(self.url + 'submit-record/', {}, HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.as_user(self.reviewer)
        response = self.client.post(self.url + 'review-record/', {}, HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.as_user(self.coordinator)
        self.study.refresh_from_db()
        response = self.client.post(f'/api/v1/studies/{self.study.pk}/records/', {
            'resource': 'courses', 'record_id': str(self.course.pk), 'revision': 1,
        }, format='json', HTTP_IF_MATCH=str(self.study.revision))
        self.assertEqual(response.status_code, 201, response.data)
        target = f'/api/v1/courses/{response.json()["target_id"]}/'
        self.as_user(self.author)
        response = self.client.get(target)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsNotNone(response.json()['source_record'])
        self.assertEqual(self.client.patch(target, {'title': 'Pinned edit'}, HTTP_IF_MATCH='1').status_code, 400)
        self.as_user(self.coordinator)
        response = self.client.post(self.url + 'assignment/', {
            'assigned_to': str(self.second.pk), 'assignment_revision': 1,
        }, format='json', HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code, 200, response.data)
        self.as_user(self.author)
        self.assert_denied(self.client.get(target))
        self.as_user(self.second)
        self.assertEqual(self.client.get(target).status_code, 200)

    def test_role_seed_creates_only_scoped_demo_accounts_and_preserves_existing_data(self):
        import io
        import tempfile
        from django.core.management import call_command, CommandError
        from backend.apps.studies.models import StudyAssignment
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'accounts.json'
            from backend.apps.frameworks.models import FrameworkVersion
            FrameworkVersion.objects.create(key='role-seed-test',type='institutional',version='test',title='SYNTHETIC',source_hash='d'*64,catalog={'standards':[{'id':'S1','indicators':[{'id':'I1','requirements':[]}]},{'id':'S2','indicators':[{'id':'I2','requirements':[]}]}]})
            call_command('seed_role_demo', credentials=str(path), stdout=io.StringIO())
            data = json.loads(path.read_text())
            self.assertEqual(len(data['accounts']), 7)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            for account in data['accounts']:
                user = get_user_model().objects.get(username=account['username'])
                self.assertFalse(user.is_staff)
                self.assertFalse(user.is_superuser)
                self.assertTrue(user.check_password(account['password']))
            self.course.refresh_from_db()
            self.assertEqual(self.course.title, 'Synthetic ACCESS101')
            self.assertEqual(StudyAssignment.objects.filter(study_id=data['study'], role='owner').count(), 1)
            before = get_user_model().objects.count()
            with self.assertRaises(CommandError):
                call_command('seed_role_demo', credentials=str(path), stdout=io.StringIO())
            self.assertEqual(get_user_model().objects.count(), before)
