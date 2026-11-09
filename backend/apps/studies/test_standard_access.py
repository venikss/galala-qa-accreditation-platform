"""Synthetic tests for assigned-standard permissions; no runtime data is used."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from backend.apps.frameworks.models import FrameworkVersion
from backend.apps.organizations.models import Faculty, Membership, Program
from backend.apps.studies.access import (
    can_edit_indicator, can_edit_standard, can_manage_standard_assignments,
    editable_standard_ids, require_assignment_manage, require_indicator_write,
)
from backend.apps.studies.models import Study, StudyAssignment
from backend.apps.studies.models import IndicatorResponse
from backend.apps.evidence.models import Evidence, EvidenceLink, EvidenceVersion


class AssignedStandardAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.author = user_model.objects.create_user(username='standard-author')
        cls.other_author = user_model.objects.create_user(username='standard-other-author')
        cls.reviewer = user_model.objects.create_user(username='standard-reviewer')
        cls.viewer = user_model.objects.create_user(username='standard-viewer')
        cls.faculty_admin = user_model.objects.create_user(username='standard-faculty-admin')
        cls.program_admin = user_model.objects.create_user(username='standard-program-admin')
        cls.outsider = user_model.objects.create_user(username='standard-outsider')
        cls.staff = user_model.objects.create_user(username='standard-staff', is_staff=True)
        cls.faculty = Faculty.objects.create(name='Synthetic standard faculty', code='SSF')
        cls.other_faculty = Faculty.objects.create(name='Other standard faculty', code='OSF')
        cls.program = Program.objects.create(faculty=cls.faculty, name='Synthetic standard program', code='SSP')
        cls.other_program = Program.objects.create(faculty=cls.faculty, name='Other standard program', code='OSP')
        cls.framework = FrameworkVersion.objects.create(
            key='synthetic-standard-access', type='program', version='1', title='Synthetic standards', source_hash='s' * 64,
            catalog={'standards': [
                {'id': 'STD-OWNED', 'code': '1', 'indicators': [{'id': 'UNRELATED-INDICATOR-A', 'requirements': [{'id': 'REQ-A'}]}]},
                {'id': 'STD-OTHER', 'code': '2', 'indicators': [{'id': 'STD-OWNED-PREFIX-BUT-OTHER', 'requirements': [{'id': 'REQ-B'}]}]},
            ]},
        )
        cls.study = Study.objects.create(
            title='Synthetic assigned-standard study', faculty=cls.faculty, program=cls.program,
            academic_year='2026', cycle='standard-access', framework=cls.framework, created_by=cls.staff,
        )
        for user, role in (
            (cls.author, 'author'), (cls.other_author, 'author'), (cls.reviewer, 'reviewer'),
            (cls.viewer, 'viewer'), (cls.program_admin, 'program_admin'),
        ):
            Membership.objects.create(user=user, faculty=cls.faculty, program=cls.program, role=role)
        Membership.objects.create(user=cls.faculty_admin, faculty=cls.faculty, role='faculty_admin')
        Membership.objects.create(user=cls.outsider, faculty=cls.other_faculty, role='author')
        StudyAssignment.objects.create(study=cls.study, user=cls.author, standard_id='STD-OWNED', role='owner')

    def test_author_edits_only_assigned_actual_standard_and_its_indicators(self):
        self.assertEqual(editable_standard_ids(self.author, self.study), ['STD-OWNED'])
        self.assertTrue(can_edit_standard(self.author, self.study, 'STD-OWNED'))
        self.assertTrue(can_edit_indicator(self.author, self.study, 'UNRELATED-INDICATOR-A'))
        self.assertFalse(can_edit_indicator(self.author, self.study, 'STD-OWNED-PREFIX-BUT-OTHER'))
        self.assertFalse(can_edit_indicator(self.author, self.study, 'not-in-framework'))
        require_indicator_write(self.author, self.study, 'UNRELATED-INDICATOR-A')
        with self.assertRaises(PermissionDenied):
            require_indicator_write(self.author, self.study, 'STD-OWNED-PREFIX-BUT-OTHER')

    def test_unassigned_author_and_reviewer_assignment_have_no_standard_write(self):
        self.assertEqual(editable_standard_ids(self.other_author, self.study), [])
        StudyAssignment.objects.create(study=self.study, user=self.other_author, standard_id='STD-OTHER', role='reviewer')
        self.assertEqual(editable_standard_ids(self.other_author, self.study), [])

    def test_owner_assignment_does_not_grant_missing_membership_access(self):
        for user in (self.reviewer, self.viewer, self.outsider):
            StudyAssignment.objects.create(study=self.study, user=user, standard_id='', role='owner')
            self.assertEqual(editable_standard_ids(user, self.study), [])
        Membership.objects.filter(user=self.author).delete()
        self.assertEqual(editable_standard_ids(self.author, self.study), [])

    def test_whole_study_owner_is_explicit_all_standard_responsibility(self):
        StudyAssignment.objects.create(study=self.study, user=self.other_author, standard_id='', role='owner')
        self.assertEqual(editable_standard_ids(self.other_author, self.study), ['STD-OWNED', 'STD-OTHER'])

    def test_admin_or_staff_keeps_broader_access_even_with_author_membership(self):
        for user in (self.faculty_admin, self.program_admin, self.staff):
            self.assertEqual(editable_standard_ids(user, self.study), ['STD-OWNED', 'STD-OTHER'])
            self.assertTrue(can_manage_standard_assignments(user, self.study))
        Membership.objects.create(user=self.author, faculty=self.faculty, program=self.program, role='program_admin')
        self.assertEqual(editable_standard_ids(self.author, self.study), ['STD-OWNED', 'STD-OTHER'])

    def test_out_of_scope_admin_membership_does_not_broaden_access(self):
        Membership.objects.create(user=self.author, faculty=self.faculty, program=self.other_program, role='program_admin')
        self.assertEqual(editable_standard_ids(self.author, self.study), ['STD-OWNED'])
        self.assertFalse(can_manage_standard_assignments(self.author, self.study))

    def test_program_membership_does_not_write_faculty_wide_study(self):
        self.study.program = None
        self.assertEqual(editable_standard_ids(self.author, self.study), [])
        self.assertEqual(editable_standard_ids(self.program_admin, self.study), [])
        self.assertEqual(editable_standard_ids(self.faculty_admin, self.study), ['STD-OWNED', 'STD-OTHER'])

    def test_only_scope_administrators_manage_assignments(self):
        Membership.objects.create(user=self.author, faculty=self.faculty, program=self.program, role='reviewer')
        for user in (self.author, self.other_author, self.reviewer, self.viewer, self.outsider, AnonymousUser()):
            self.assertFalse(can_manage_standard_assignments(user, self.study))
            with self.assertRaises(PermissionDenied):
                require_assignment_manage(user, self.study)
        require_assignment_manage(self.faculty_admin, self.study)
        self.assertEqual(editable_standard_ids(AnonymousUser(), self.study), [])

    def test_reassignment_moves_write_scope_without_granting_new_memberships(self):
        assignment = StudyAssignment.objects.get(study=self.study, user=self.author, role='owner')
        assignment.user = self.other_author
        assignment.save(update_fields=['user'])
        self.assertEqual(editable_standard_ids(self.author, self.study), [])
        self.assertEqual(editable_standard_ids(self.other_author, self.study), ['STD-OWNED'])

    def test_response_api_checks_assigned_standard_on_create_and_update(self):
        client = APIClient()
        client.force_authenticate(self.author)
        permitted = client.post('/api/v1/responses/', {
            'study': str(self.study.pk), 'indicator_id': 'UNRELATED-INDICATOR-A', 'narrative': 'Owned draft',
        }, format='json')
        self.assertEqual(permitted.status_code, 201, permitted.data)
        blocked = client.post('/api/v1/responses/', {
            'study': str(self.study.pk), 'indicator_id': 'STD-OWNED-PREFIX-BUT-OTHER', 'narrative': 'Unowned draft',
        }, format='json')
        self.assertEqual(blocked.status_code, 403, blocked.data)
        other = IndicatorResponse.objects.create(study=self.study, indicator_id='STD-OWNED-PREFIX-BUT-OTHER')
        path = f'/api/v1/responses/{other.pk}/'
        read = client.get(path)
        self.assertEqual(read.status_code, 200)
        self.assertFalse(read.json()['permissions']['write'])
        changed = client.patch(path, {'narrative': 'Forbidden'}, format='json', HTTP_IF_MATCH='1')
        self.assertEqual(changed.status_code, 403)
        owned_path = f'/api/v1/responses/{permitted.json()["id"]}/'
        changed = client.patch(owned_path, {'narrative': 'Allowed'}, format='json', HTTP_IF_MATCH='1')
        self.assertEqual(changed.status_code, 200, changed.data)
        client.force_authenticate(self.faculty_admin)
        changed = client.patch(path, {'narrative': 'Scoped administrator'}, format='json', HTTP_IF_MATCH='1')
        self.assertEqual(changed.status_code, 200, changed.data)

    def test_evidence_link_changes_check_original_and_destination_standard(self):
        evidence = Evidence.objects.create(study=self.study, code='ACCESS-EVIDENCE', title='Synthetic', created_by=self.staff)
        version = EvidenceVersion.objects.create(
            evidence=evidence, number=1, file='synthetic-standard-access.txt', original_name='synthetic.txt',
            sha256='f' * 64, size=1, scan_status='accepted', created_by=self.staff,
        )
        client = APIClient()
        client.force_authenticate(self.author)
        blocked = client.post('/api/v1/evidence-links/', {
            'study': str(self.study.pk), 'indicator_id': 'STD-OWNED-PREFIX-BUT-OTHER',
            'requirement_id': 'REQ-B', 'evidence_version': str(version.pk),
        }, format='json')
        self.assertEqual(blocked.status_code, 403)
        owned = EvidenceLink.objects.create(study=self.study, indicator_id='UNRELATED-INDICATOR-A', requirement_id='REQ-A', evidence_version=version)
        other = EvidenceLink.objects.create(study=self.study, indicator_id='STD-OWNED-PREFIX-BUT-OTHER', requirement_id='REQ-B', evidence_version=version)
        replacement = EvidenceVersion.objects.create(
            evidence=evidence, number=2, file='synthetic-standard-replacement.txt', original_name='replacement.txt',
            sha256='e' * 64, size=1, scan_status='accepted', created_by=self.staff,
        )
        for link, indicator, requirement in (
            (other, 'UNRELATED-INDICATOR-A', 'REQ-A'),
            (owned, 'STD-OWNED-PREFIX-BUT-OTHER', 'REQ-B'),
        ):
            changed = client.patch(f'/api/v1/evidence-links/{link.pk}/', {
                'indicator_id': indicator, 'requirement_id': requirement, 'evidence_version': str(replacement.pk),
            }, format='json')
            self.assertEqual(changed.status_code, 403, changed.data)
        self.assertEqual(client.delete(f'/api/v1/evidence-links/{other.pk}/').status_code, 403)
        self.assertEqual(client.delete(f'/api/v1/evidence-links/{owned.pk}/').status_code, 204)
        created = client.post('/api/v1/evidence-links/', {
            'study': str(self.study.pk), 'indicator_id': 'UNRELATED-INDICATOR-A',
            'requirement_id': 'REQ-A', 'evidence_version': str(version.pk),
        }, format='json')
        self.assertEqual(created.status_code, 201, created.data)

    def test_author_cannot_self_assign_even_with_reviewer_membership(self):
        Membership.objects.create(user=self.author, faculty=self.faculty, program=self.program, role='reviewer')
        client = APIClient()
        client.force_authenticate(self.author)
        blocked = client.post('/api/v1/assignments/', {
            'study': str(self.study.pk), 'user': str(self.author.pk), 'standard_id': 'STD-OTHER', 'role': 'owner',
        }, format='json')
        self.assertEqual(blocked.status_code, 403, blocked.data)
        assignment = StudyAssignment.objects.get(study=self.study, user=self.author, role='owner')
        path = f'/api/v1/assignments/{assignment.pk}/'
        self.assertEqual(client.patch(path, {'standard_id': 'STD-OTHER'}, format='json').status_code, 403)
        self.assertEqual(client.delete(path).status_code, 403)
        self.assertTrue(StudyAssignment.objects.filter(pk=assignment.pk, standard_id='STD-OWNED').exists())
        client.force_authenticate(self.faculty_admin)
        allowed = client.post('/api/v1/assignments/', {
            'study': str(self.study.pk), 'user': str(self.other_author.pk), 'standard_id': 'STD-OTHER', 'role': 'owner',
        }, format='json')
        self.assertEqual(allowed.status_code, 201, allowed.data)

    def test_metadata_import_cannot_bypass_standard_write_check(self):
        client = APIClient()
        client.force_authenticate(self.author)
        imported = client.post(f'/api/v1/studies/{self.study.pk}/import/', {
            'payload': {'framework': self.framework.catalog, 'responses': [
                {'indicator_id': 'STD-OWNED-PREFIX-BUT-OTHER', 'narrative': 'Not assigned'},
            ]},
        }, format='json', HTTP_IF_MATCH='1')
        self.assertEqual(imported.status_code, 403, imported.data)
        self.assertFalse(self.study.responses.exists())
