from backend.apps.records.models import WorkspaceRecord
from django.conf import settings
from django.db import models
from backend.api.models import Record, ImmutableRecord

class CourseRecord(WorkspaceRecord):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='courses', null=True, blank=True)
    definition = models.ForeignKey('records.CourseDefinition', on_delete=models.PROTECT, null=True, blank=True)
    course_code = models.CharField(max_length=40)
    title = models.CharField(max_length=300)
    payload = models.JSONField(default=dict)
    revision = models.PositiveIntegerField(default=1)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['workspace', 'course_code'],name='courserecord_workspace_identity'), models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False)), name='courserecord_one_owner'), models.UniqueConstraint(fields=['study','course_code','source_scope_key'], name='study_course_source_scope')]

class CourseRevision(ImmutableRecord):
    course = models.ForeignKey(CourseRecord, on_delete=models.PROTECT, related_name='history')
    number = models.PositiveIntegerField()
    payload = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['course','number'], name='course_revision_number')]

class AcademicDataset(WorkspaceRecord):
    KINDS = ('profile','team','students','staff','resources','program_specification','program_report','qualification_description','curriculum_mapping','attainment','course_catalog','course_policy')
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='datasets', null=True, blank=True)
    kind = models.CharField(max_length=40, choices=[(k,k) for k in KINDS])
    code = models.CharField(max_length=100)
    title = models.CharField(max_length=300)
    period = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    revision = models.PositiveIntegerField(default=1)
    approved_revision = models.PositiveIntegerField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    class Meta:
        constraints = [models.UniqueConstraint(fields=['workspace', 'kind', 'code', 'period'],name='academicdataset_workspace_identity'), models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False)), name='academicdataset_one_owner'), models.UniqueConstraint(fields=['study','kind','code','period','source_scope_key'], name='dataset_study_source_scope')]

class DatasetRevision(ImmutableRecord):
    dataset = models.ForeignKey(AcademicDataset, on_delete=models.PROTECT, related_name='history')
    number = models.PositiveIntegerField()
    payload = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['dataset','number'], name='dataset_revision_number')]
