"""Create isolated, explicitly synthetic examples for the six account flows."""
import json
import os
import secrets
from pathlib import Path
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from backend.apps.organizations.models import Faculty, Program, Membership
from backend.apps.frameworks.models import FrameworkVersion
from backend.apps.studies.models import Study, StudyAssignment
from backend.apps.studies.services import initialize_applicability
from backend.apps.academics.models import CourseRecord, CourseRevision
from backend.models.course_data import FullCourseData
from backend.apps.records.models import RecordWorkspace, CourseWorkflow, CourseDefinition
from backend.apps.records.revisions import capture_revision


class Command(BaseCommand):
    help = 'Add isolated synthetic role accounts and draft courses; never reset existing records or privileges.'

    def add_arguments(self, parser):
        parser.add_argument('--credentials', required=True, help='New private JSON credentials file; refuses to overwrite.')
        parser.add_argument('--if-missing', action='store_true', help='Development startup: preserve an already-created demo unchanged.')

    def handle(self, *args, **options):
        destination = Path(options['credentials'])
        if options['if_missing'] and not settings.DEBUG:
            raise CommandError('Automatic demo seeding requires DJANGO_DEBUG=1. Disable GALALA_SEED_ROLE_DEMO outside local development.')
        roles = [('qc.head', 'reviewer'), ('cs.qm', 'faculty_admin'), ('ais.pd', 'program_admin'),
                 ('doctor.a', 'author'), ('doctor.b', 'author'), ('ext.reviewer', 'viewer'), ('std.owner', 'author')]
        usernames = ['demo.' + name for name, _ in roles]
        User = get_user_model()
        if options['if_missing'] and User.objects.filter(username__in=usernames).count()==len(usernames) and Faculty.objects.filter(code__in=['QA-DEMO','QA-DEMO-OTHER']).count()==2:
            self.stdout.write('Demo accounts already exist. Existing passwords, assignments and records were preserved.')
            return
        if destination.exists():
            raise CommandError('Credentials file already exists; existing credentials were preserved.')
        if User.objects.filter(username__in=usernames).exists() or Faculty.objects.filter(code__in=['QA-DEMO', 'QA-DEMO-OTHER']).exists():
            raise CommandError('Demo names already exist. Existing accounts, passwords and records were preserved.')
        institutional = FrameworkVersion.objects.filter(type='institutional').order_by('-created_at').first()
        if not institutional or len(institutional.catalog.get('standards', [])) < 2:
            raise CommandError('An institutional framework with at least two standards is required.')
        administrator = User.objects.filter(is_staff=True,is_active=True).order_by('pk').first()
        if not administrator:
            raise CommandError('An active platform administrator is required to seed isolated demo records.')
        # Create the output exclusively before any DB mutation. Never print passwords.
        descriptor = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(descriptor, 'w') as credentials, transaction.atomic():
                college = Faculty.objects.create(code='QA-DEMO', name='DEMO QA Access College')
                other = Faculty.objects.create(code='QA-DEMO-OTHER', name='DEMO Other College')
                program = Program.objects.create(faculty=college, code='AIS-DEMO', name='DEMO Artificial Intelligence Program')
                other_program = Program.objects.create(faculty=other, code='OTHER-DEMO', name='DEMO Other Program')
                users = {}
                logins = []
                for short, role in roles:
                    password = secrets.token_urlsafe(18)
                    person = User.objects.create_user(username='demo.' + short, password=password,
                        first_name='DEMO', last_name=short, email='demo.' + short + '@example.invalid', is_staff=False, is_superuser=False)
                    users[short] = person
                    scope_program = program if short in ['ais.pd', 'doctor.a', 'doctor.b'] else None
                    if short == 'qc.head':
                        for faculty in Faculty.objects.all():
                            Membership.objects.create(user=person, faculty=faculty, role='reviewer')
                    else:
                        Membership.objects.create(user=person, faculty=college, program=scope_program, role=role)
                    logins.append({'username': person.username, 'password': password, 'role': role,
                                   'faculty': 'Every current faculty' if short == 'qc.head' else college.name,
                                   'program': scope_program.name if scope_program else 'All faculty programs'})
                workspace = RecordWorkspace.objects.create(faculty=college, program=program, academic_year='2026/2027', semester='fall', created_by=users['ais.pd'])
                other_workspace = RecordWorkspace.objects.create(faculty=other, program=other_program, academic_year='2026/2027', semester='fall', created_by=administrator)
                courses = []
                for code, assignee, scope in [('DEMO101', users['doctor.a'], workspace), ('DEMO102', users['doctor.b'], workspace), ('OTHER101', None, other_workspace)]:
                    payload = FullCourseData().model_dump(mode='json')
                    title = 'SYNTHETIC role training ' + code
                    payload['course_info'].update(course_code=code, course_name=title, academic_year=scope.academic_year,
                        semester='Fall', faculty=scope.faculty.name, academic_program=scope.program.name,
                        coordinator_name='Synthetic role training only', university='Galala University DEMO')
                    payload['_supporting_evidence'] = {}
                    payload['sources'] = {}
                    payload['examinations'] = []
                    definition = CourseDefinition.objects.create(faculty=scope.faculty, code=code, title=title)
                    creator = users['ais.pd'] if scope.pk == workspace.pk else administrator
                    course = CourseRecord.objects.create(workspace=scope, definition=definition, course_code=code,
                        title=title, payload=payload, assigned_to=assignee, created_by=creator)
                    CourseRevision.objects.create(course=course, number=1, payload=payload, created_by=creator)
                    capture_revision(course, creator)
                    CourseWorkflow.objects.create(course=course, reviewer=users['qc.head'])
                    courses.append({'id': str(course.pk), 'code': code, 'assigned_to': assignee.username if assignee else None})
                study = Study.objects.create(title='DEMO standard ownership training', faculty=college,
                    academic_year='2026/2027', cycle='DEMO role training', framework=institutional, created_by=users['cs.qm'])
                initialize_applicability(study)
                standards = institutional.catalog['standards']
                StudyAssignment.objects.create(study=study, user=users['std.owner'], standard_id=standards[0]['id'], role='owner')
                StudyAssignment.objects.create(study=study, user=users['qc.head'], standard_id='', role='reviewer')
                data = {'notice': 'Synthetic local training only. Draft examples do not represent approved academic evidence.',
                        'url': 'http://localhost:8080', 'accounts': logins, 'workspace': str(workspace.pk),
                        'study': str(study.pk), 'assigned_standard': standards[0]['id'],
                        'unassigned_standard': standards[1]['id'], 'courses': courses}
                json.dump(data, credentials, indent=2)
                credentials.flush()
        except BaseException:
            destination.unlink(missing_ok=True)
            raise
        self.stdout.write(self.style.SUCCESS('Created 7 non-administrator demo accounts, 2 isolated colleges, 3 draft courses and 1 study. Private credentials saved to the requested file.'))
