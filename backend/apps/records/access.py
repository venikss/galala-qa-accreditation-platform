"""Course access follows attachments, historical references and frozen exports."""
from uuid import UUID
from django.db.models import Q
from rest_framework.exceptions import PermissionDenied
from backend.api.permissions import accessible_courses, can_access_course, course_scope_restricted
from .scopes import owner_filter, scope_of


def snapshot_accessible(user, payload, scope, write=False):
    if not course_scope_restricted(user, scope, write=write):
        return True
    ids = set()
    for row in payload.get('courses', []):
        try:
            ids.add(UUID(str(row['id'])))
        except (KeyError, ValueError, TypeError):
            return False
    allowed = set(accessible_courses(user, write=write).filter(pk__in=ids).values_list('pk', flat=True))
    return ids <= allowed


def export_accessible(user, job, write=False):
    scope = job.workspace if job.workspace_id else job.study
    if course_scope_restricted(user, scope, write=write) and job.course_id:
        from backend.apps.academics.models import CourseRecord
        if not accessible_courses(user, write=write, queryset=CourseRecord.all_objects.all()).filter(pk=job.course_id).exists():
            return False
    return snapshot_accessible(user, job.frozen_snapshot.payload, scope, write=write)


def restricted_course_evidence_ids(user, scope, write=False):
    """An attachment remains protected when an older course revision cites it."""
    if not course_scope_restricted(user, scope, write=write):
        return set()
    from backend.apps.academics.models import CourseRecord
    from backend.apps.evidence.models import EvidenceVersion
    from backend.apps.publishing.models import GeneratedEvidence
    courses = CourseRecord.all_objects.filter(**owner_filter(scope)).exclude(
        pk__in=accessible_courses(user, write=write, queryset=CourseRecord.all_objects.all()).values('pk'))
    versions, assets = set(), set()
    for course in courses:
        for payload in [course.payload, *course.history.values_list('payload', flat=True)]:
            groups = list(payload.get('_supporting_evidence', {}).values())
            groups.append(payload.get('_intake_sources', []))
            for exam in payload.get('examinations', []):
                groups.extend([exam.get('evidence', []), exam.get('answer_keys', [])])
            for group in groups:
                for ref in group:
                    if ref.get('version_id'):
                        versions.add(str(ref['version_id']))
                    if ref.get('evidence_id'):
                        assets.add(str(ref['evidence_id']))
    assets.update(str(key) for key in EvidenceVersion.objects.filter(pk__in=versions).values_list('evidence_id', flat=True))
    for registration in GeneratedEvidence.objects.filter(**owner_filter(scope,'evidence__')).select_related('job__record_snapshot', 'job__snapshot'):
        if not export_accessible(user, registration.job, write=write):
            assets.add(str(registration.evidence_id))
    return assets


def filter_course_related_records(user, qs):
    from backend.apps.academics.models import CourseRecord, AcademicDataset
    from backend.apps.evidence.models import Evidence
    if qs.model is CourseRecord:
        return accessible_courses(user, queryset=qs)
    if qs.model is AcademicDataset:
        # Other program records keep their scope. A course report cannot bypass
        # the course restriction by using its separate dataset endpoint.
        return qs.filter(Q(payload__course_id__isnull=True) | Q(payload__course_id=None) | Q(payload__course_id='') |
                         Q(payload__course_id__in=[str(key) for key in accessible_courses(user).values_list('pk', flat=True)]))
    if qs.model is Evidence:
        denied = set()
        scopes = {}
        for asset in qs.select_related('workspace', 'study'):
            scope = scope_of(asset)
            scopes[(scope._meta.label, scope.pk)] = scope
        for scope in scopes.values():
            denied.update(restricted_course_evidence_ids(user, scope))
        return qs.exclude(pk__in=denied)
    return qs


def require_course_related_write(user, obj):
    from backend.apps.academics.models import CourseRecord, AcademicDataset
    from backend.apps.evidence.models import Evidence
    from backend.api.permissions import require_course_access
    if isinstance(obj, CourseRecord):
        require_course_access(user, obj, write=True)
    elif isinstance(obj, AcademicDataset) and obj.payload.get('course_id'):
        course = CourseRecord.all_objects.filter(pk=obj.payload['course_id']).first()
        if not course or not can_access_course(user, course, write=True):
            raise PermissionDenied('Write access to the linked course is required.')
    elif isinstance(obj, Evidence) and str(obj.pk) in restricted_course_evidence_ids(user, scope_of(obj), write=True):
        raise PermissionDenied('Write access to the course using this evidence is required.')


def require_evidence_access(user, evidence):
    if str(evidence.pk) in restricted_course_evidence_ids(user, scope_of(evidence)):
        raise PermissionDenied('Access to the course using this evidence is required.')
