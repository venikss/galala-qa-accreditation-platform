from django.db.models import Q
from rest_framework.exceptions import PermissionDenied
from backend.apps.organizations.models import Membership
from backend.apps.studies.models import Study

WRITE_ROLES = ('faculty_admin', 'program_admin', 'author')
APPROVE_ROLES = ('faculty_admin', 'program_admin', 'reviewer')

def memberships_for(user, write=False, approve=False):
    roles = APPROVE_ROLES if approve else WRITE_ROLES if write else None
    qs = Membership.objects.filter(user=user)
    return qs.filter(role__in=roles) if roles else qs

def accessible_studies(user, write=False, approve=False):
    if not user.is_authenticated:
        return Study.objects.none()
    if user.is_staff:
        return Study.objects.all()
    condition = Q(pk__in=[])
    for membership in memberships_for(user, write=write, approve=approve):
        condition |= Q(faculty_id=membership.faculty_id, program_id=membership.program_id) if membership.program_id else Q(faculty_id=membership.faculty_id)
    return Study.objects.filter(condition)

def require_study_access(user, study, write=False, approve=False):
    if not accessible_studies(user, write=write, approve=approve).filter(pk=study.pk).exists():
        raise PermissionDenied('You do not have permission for this study.')

def require_scope(user, faculty, program=None, write=False):
    if user.is_staff:
        return
    qs = memberships_for(user, write=write).filter(faculty=faculty)
    qs = qs.filter(Q(program__isnull=True) | Q(program=program)) if program else qs.filter(program__isnull=True)
    if not qs.exists():
        raise PermissionDenied('You do not have permission for this faculty/program scope.')


def accessible_workspaces(user, write=False, approve=False):
    from backend.apps.records.models import RecordWorkspace
    if not user.is_authenticated:
        return RecordWorkspace.objects.none()
    if user.is_staff:
        return RecordWorkspace.objects.all()
    condition = Q(pk__in=[])
    for membership in memberships_for(user, write=write, approve=approve):
        condition |= Q(faculty_id=membership.faculty_id, program_id=membership.program_id) if membership.program_id else Q(faculty_id=membership.faculty_id)
    return RecordWorkspace.objects.filter(condition)


def require_workspace_access(user, workspace, write=False, approve=False):
    if not accessible_workspaces(user,write=write,approve=approve).filter(pk=workspace.pk).exists():
        raise PermissionDenied('You do not have permission for this record workspace.')


def require_record_scope(user, scope, write=False, approve=False):
    from backend.apps.records.models import RecordWorkspace
    if isinstance(scope, RecordWorkspace):
        require_workspace_access(user,scope,write=write,approve=approve)
    else:
        require_study_access(user,scope,write=write,approve=approve)


def scoped_memberships(user, scope, write=False, approve=False):
    """Memberships that actually cover this scope, including faculty-wide roles."""
    qs = memberships_for(user, write=write, approve=approve).filter(faculty_id=scope.faculty_id)
    return qs.filter(Q(program__isnull=True) | Q(program_id=scope.program_id)) if scope.program_id else qs.filter(program__isnull=True)


def course_scope_restricted(user, scope, write=False):
    """Only Author memberships need the assignment/creator constraint."""
    if not user.is_authenticated:
        return True
    if user.is_staff:
        return False
    return not scoped_memberships(user, scope, write=write).exclude(role='author').exists()


def accessible_courses(user, write=False, approve=False, queryset=None):
    """Union scoped capabilities without letting an Author role widen course access.

    Read-only memberships retain their broad reads. They never widen an Author's
    write capability; only an overlapping administrator membership does that.
    """
    from backend.apps.academics.models import CourseRecord
    qs = queryset if queryset is not None else CourseRecord.objects.all()
    if not user.is_authenticated:
        return qs.none()
    if user.is_staff:
        return qs
    allowed = Q(pk__in=[])
    for membership in memberships_for(user, write=write, approve=approve):
        scope = Q(workspace__faculty_id=membership.faculty_id) | Q(study__faculty_id=membership.faculty_id)
        if membership.program_id:
            scope &= Q(workspace__program_id=membership.program_id) | Q(study__program_id=membership.program_id)
        if membership.role == 'author':
            from backend.apps.records.models import StudyRecordLink
            originals = CourseRecord.all_objects.filter(workspace__faculty_id=membership.faculty_id).filter(Q(assigned_to=user) | Q(created_by=user))
            if membership.program_id:
                originals = originals.filter(workspace__program_id=membership.program_id)
            selections = StudyRecordLink.objects.filter(active=True,source__resource='courses',source__record_id__in=originals.values('pk')).values('target_id')
            scope &= Q(assigned_to=user) | Q(created_by=user) | Q(pk__in=selections)
        allowed |= scope
    return qs.filter(allowed).distinct()


def can_access_course(user, course, write=False, approve=False):
    from backend.apps.academics.models import CourseRecord
    return accessible_courses(user, write=write, approve=approve, queryset=CourseRecord.all_objects.all()).filter(pk=course.pk).exists()


def require_course_access(user, course, write=False, approve=False):
    if not can_access_course(user, course, write=write, approve=approve):
        raise PermissionDenied('You do not have permission for this course. Authors can access only courses assigned to them or created by them.')
