from django.conf import settings
from django.db import models
from backend.api.models import Record, ImmutableRecord

class Study(Record):
    title = models.CharField(max_length=300)
    faculty = models.ForeignKey('organizations.Faculty', on_delete=models.PROTECT)
    program = models.ForeignKey('organizations.Program', on_delete=models.PROTECT, null=True, blank=True)
    academic_year = models.CharField(max_length=30)
    cycle = models.CharField(max_length=100)
    framework = models.ForeignKey('frameworks.FrameworkVersion', on_delete=models.PROTECT)
    template = models.ForeignKey('frameworks.TemplateVersion', on_delete=models.PROTECT, null=True, blank=True)
    profile = models.CharField(max_length=50, default='full', choices=[('full','full'), ('faculty_without_postgraduate','faculty_without_postgraduate')])
    status = models.CharField(max_length=30, default='draft', choices=[('draft','draft'),('in_review','in_review'),('approved','approved')])
    revision = models.PositiveIntegerField(default=1)
    collection_plan_required = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['faculty','program','academic_year','cycle','framework'],condition=models.Q(program__isnull=False), name='study_program_cycle'),
            models.UniqueConstraint(fields=['faculty','academic_year','cycle','framework'],condition=models.Q(program__isnull=True), name='study_faculty_cycle'),
        ]

class Applicability(Record):
    study = models.ForeignKey(Study, on_delete=models.CASCADE, related_name='applicability')
    indicator_id = models.CharField(max_length=100)
    applicable = models.BooleanField(default=True)
    reason = models.TextField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['study','indicator_id'], name='study_indicator_applicability')]

class IndicatorResponse(Record):
    study = models.ForeignKey(Study, on_delete=models.CASCADE, related_name='responses')
    indicator_id = models.CharField(max_length=100)
    narrative = models.TextField(blank=True)
    strengths = models.TextField(blank=True)
    weaknesses = models.TextField(blank=True)
    compliance = models.CharField(max_length=30, default='unassessed', choices=[(r,r) for r in ('unassessed','fulfilled','partial','not_fulfilled')])
    requirement_answers = models.JSONField(default=dict)
    revision = models.PositiveIntegerField(default=1)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['study','indicator_id'], name='study_indicator_response')]

class NarrativeRevision(ImmutableRecord):
    response = models.ForeignKey(IndicatorResponse, on_delete=models.PROTECT, related_name='history')
    number = models.PositiveIntegerField()
    payload = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['response','number'], name='response_revision_number')]

class StudySnapshot(ImmutableRecord):
    study = models.ForeignKey(Study, on_delete=models.PROTECT, related_name='snapshots')
    revision = models.PositiveIntegerField()
    payload = models.JSONField()
    content_hash = models.CharField(max_length=64)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    approved = models.BooleanField(default=False)

class StudyAssignment(Record):
    study = models.ForeignKey(Study, on_delete=models.PROTECT, related_name='assignments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    standard_id = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=20, choices=[('owner','owner'),('reviewer','reviewer')])
    deadline = models.DateField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['study','user','standard_id','role'], name='study_assignment_scope')]

class RequirementWaiver(ImmutableRecord):
    """A reviewer decision, distinct from an author's proposed non-applicability."""
    study = models.ForeignKey(Study, on_delete=models.PROTECT, related_name='requirement_waivers')
    indicator_id = models.CharField(max_length=100)
    requirement_id = models.CharField(max_length=120)
    reason = models.TextField()
    approved = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
