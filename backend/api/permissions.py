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
