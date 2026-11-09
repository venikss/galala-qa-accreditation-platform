"""Standard ownership narrows author writes without granting study access."""
from django.db.models import Q
from rest_framework.exceptions import PermissionDenied

from backend.apps.organizations.models import Membership
from backend.apps.studies.models import StudyAssignment


def _scope_memberships(user, study):
    """Use the same faculty/program membership match as the study scope guard."""
    memberships = Membership.objects.filter(user=user, faculty_id=study.faculty_id)
    if study.program_id:
        return memberships.filter(Q(program__isnull=True) | Q(program_id=study.program_id))
    return memberships.filter(program__isnull=True)


def can_manage_standard_assignments(user, study):
    """Only a scoped administrator may grant or change standard responsibility."""
    if not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    return _scope_memberships(user, study).filter(role__in=('faculty_admin', 'program_admin')).exists()


def require_assignment_manage(user, study):
    if not can_manage_standard_assignments(user, study):
        raise PermissionDenied('Only a faculty or program administrator can manage study assignments.')


def editable_standard_ids(user, study):
    """Return actual framework IDs the user may edit, in framework order.

    A whole-study owner assignment explicitly covers every standard. A reviewer
    assignment never grants writing, and an owner assignment without an existing
    author membership in the study's scope grants no access.
    """
    if not user.is_authenticated:
        return []
    standard_ids = list(dict.fromkeys(
        str(standard['id'])
        for standard in study.framework.catalog.get('standards', [])
        if standard.get('id') is not None
    ))
    if can_manage_standard_assignments(user, study):
        return standard_ids
    if not _scope_memberships(user, study).filter(role='author').exists():
        return []
    owned = set(StudyAssignment.objects.filter(
        study=study, user=user, role='owner',
    ).values_list('standard_id', flat=True))
    if '' in owned:
        return standard_ids
    return [standard_id for standard_id in standard_ids if standard_id in owned]


def can_edit_standard(user, study, standard_id):
    return str(standard_id) in editable_standard_ids(user, study)


def can_edit_indicator(user, study, indicator_id):
    """Resolve ownership through the selected framework, never an ID prefix."""
    indicator_id = str(indicator_id)
    for standard in study.framework.catalog.get('standards', []):
        if any(str(indicator.get('id')) == indicator_id for indicator in standard.get('indicators', [])):
            return can_edit_standard(user, study, standard.get('id'))
    return False


def require_indicator_write(user, study, indicator_id):
    if not can_edit_indicator(user, study, indicator_id):
        raise PermissionDenied('You may edit only indicators within your assigned standards.')
