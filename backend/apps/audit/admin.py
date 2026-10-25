from django.contrib import admin
from backend.apps.audit.models import AuditEvent
from backend.apps.organizations.models import Faculty, Program, Membership
from backend.apps.frameworks.models import SourceDocument, FrameworkVersion, TemplateVersion
from backend.apps.studies.models import Study, Applicability, IndicatorResponse, NarrativeRevision, StudySnapshot, StudyAssignment
from backend.apps.evidence.models import Evidence, EvidenceVersion, EvidenceLink
from backend.apps.academics.models import CourseRecord, CourseRevision
from backend.apps.selfstudy.models import StudySection
from backend.apps.reviews.models import ReviewDecision
from backend.apps.improvement.models import KPIObservation, ImprovementAction, SurveySummary

class InspectOnlyAdmin(admin.ModelAdmin):
    """Mutations go through scoped API services; admin cannot bypass revision workflows."""
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

for model in (AuditEvent,Faculty,Program,Membership,SourceDocument,FrameworkVersion,TemplateVersion,
    Study,Applicability,IndicatorResponse,NarrativeRevision,StudySnapshot,StudyAssignment,
    Evidence,EvidenceVersion,EvidenceLink,CourseRecord,CourseRevision,StudySection,ReviewDecision,
    KPIObservation,ImprovementAction,SurveySummary):
    admin.site.register(model,InspectOnlyAdmin)
