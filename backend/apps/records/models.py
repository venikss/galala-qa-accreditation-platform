from django.conf import settings
from django.db import models
from backend.api.models import Record, ImmutableRecord

class RecordWorkspace(Record):
    """An organizational reporting period, independent of accreditation projects."""
    faculty = models.ForeignKey('organizations.Faculty', on_delete=models.PROTECT)
    program = models.ForeignKey('organizations.Program', on_delete=models.PROTECT, null=True, blank=True)
    academic_year = models.CharField(max_length=30)
    semester = models.CharField(max_length=12, default='year', choices=[(x,x) for x in ('year','fall','spring','summer')])
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    @property
    def courses(self): return self.courserecord_records
    @property
    def datasets(self): return self.academicdataset_records
    @property
    def evidence(self): return self.evidence_records
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['faculty','program','academic_year','semester'], condition=models.Q(program__isnull=False), name='record_workspace_program_period'),
            models.UniqueConstraint(fields=['faculty','academic_year','semester'], condition=models.Q(program__isnull=True), name='record_workspace_faculty_period'),
        ]

class ActiveRecordManager(models.Manager):
    def get_queryset(self):return super().get_queryset().filter(archived=False)

class WorkspaceRecord(Record):
    archived = models.BooleanField(default=False)
    objects = ActiveRecordManager()
    all_objects = models.Manager()
    source_scope_key = models.CharField(max_length=72,blank=True,default='')
    workspace = models.ForeignKey(RecordWorkspace, on_delete=models.PROTECT, null=True, blank=True, related_name='%(class)s_records')
    revision = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    submitted_revision = models.PositiveIntegerField(null=True, blank=True)
    approved_revision = models.PositiveIntegerField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+')
    class Meta:
        abstract = True

class CourseDefinition(Record):
    faculty = models.ForeignKey('organizations.Faculty', on_delete=models.PROTECT)
    code = models.CharField(max_length=40)
    title = models.CharField(max_length=300)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['faculty','code'], name='course_definition_faculty_code')]

class RecordRevision(ImmutableRecord):
    """Complete typed record envelope; original IDs and field values stay canonical."""
    resource = models.CharField(max_length=20)
    record_id = models.UUIDField()
    number = models.PositiveIntegerField()
    payload = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['resource','record_id','number'], name='shared_record_revision')]

class RecordReview(ImmutableRecord):
    revision = models.ForeignKey(RecordRevision, on_delete=models.PROTECT, related_name='reviews')
    approved = models.BooleanField()
    comment = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

class StudyRecordLink(Record):
    """Explicit pin from a shared revision to a study-owned report projection."""
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='record_links')
    source = models.ForeignKey(RecordRevision, on_delete=models.PROTECT)
    target_id = models.UUIDField()
    # Evidence version and course ID remapping retained for dependent datasets.
    reference_map = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['study','source'], name='study_shared_revision'),
                       models.UniqueConstraint(fields=['study','target_id'], name='study_record_target')]

class RecordSnapshot(ImmutableRecord):
    workspace = models.ForeignKey(RecordWorkspace,on_delete=models.PROTECT)
    revision = models.PositiveIntegerField()
    payload = models.JSONField()
    content_hash = models.CharField(max_length=64)
    approved = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)

class StudySetupPolicy(Record):
    kind = models.CharField(max_length=20,unique=True,choices=[('institutional','institutional'),('program','program')])
    framework = models.ForeignKey('frameworks.FrameworkVersion',on_delete=models.PROTECT)
    template = models.ForeignKey('frameworks.TemplateVersion',on_delete=models.PROTECT,null=True,blank=True)
    profile = models.CharField(max_length=50,default='full',choices=[('full','full'),('faculty_without_postgraduate','faculty_without_postgraduate')])
    enabled = models.BooleanField(default=True)
    def __str__(self):return self.kind
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.framework.type!=self.kind:raise ValidationError('Study type and framework must match.')
        if self.template_id and (self.kind!='institutional' or self.template.key!='faculty-self-study'):
            raise ValidationError('Select a compatible self-study template.')
        if self.profile!='full' and self.kind!='institutional':raise ValidationError('Faculty profile requires institutional framework.')

class LegacyRecordImport(ImmutableRecord):
    workspace = models.ForeignKey(RecordWorkspace,on_delete=models.PROTECT)
    resource = models.CharField(max_length=20)
    original_id = models.UUIDField()
    target_id = models.UUIDField()
    provenance = models.JSONField()
    reference_map = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['workspace','resource','original_id'],name='legacy_record_import_once')]

class StudyCollectionPlan(ImmutableRecord):
    study = models.ForeignKey('studies.Study',on_delete=models.PROTECT,related_name='collection_plans')
    number = models.PositiveIntegerField()
    rules = models.JSONField(default=list)
    rationale = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['study','number'],name='study_collection_plan_version')]

class CollectionPlanConfirmation(ImmutableRecord):
    plan = models.OneToOneField(StudyCollectionPlan,on_delete=models.PROTECT,related_name='confirmation')
    comment = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)

class AcademicImportPreview(ImmutableRecord):
    workspace=models.ForeignKey(RecordWorkspace,on_delete=models.PROTECT)
    rows=models.JSONField()
    content_hash=models.CharField(max_length=64)
    expires_at=models.DateTimeField()
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)

class AcademicImportCommit(ImmutableRecord):
    preview=models.OneToOneField(AcademicImportPreview,on_delete=models.PROTECT,related_name='receipt')
    record_ids=models.JSONField()
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)

class CourseWorkflow(Record):
    course=models.OneToOneField('academics.CourseRecord',on_delete=models.PROTECT,related_name='workflow_task')
    reviewer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')
    due_at=models.DateTimeField(null=True,blank=True)
    revision=models.PositiveIntegerField(default=1)

class CourseStageDecision(ImmutableRecord):
    course=models.ForeignKey('academics.CourseRecord',on_delete=models.PROTECT,related_name='stage_decisions')
    stage=models.CharField(max_length=20,choices=[('specification','specification'),('complete_file','complete_file')])
    state=models.CharField(max_length=20,choices=[(x,x) for x in ('submitted','returned','approved')])
    course_revision=models.PositiveIntegerField()
    content_hash=models.CharField(max_length=64)
    snapshot=models.JSONField()
    comment=models.TextField(blank=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)

class CourseWorkflowComment(Record):
    course=models.ForeignKey('academics.CourseRecord',on_delete=models.PROTECT,related_name='workflow_comments')
    section=models.CharField(max_length=100)
    text=models.TextField()
    resolved=models.BooleanField(default=False)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')
    resolved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')

class CourseExamination(Record):
    external_id=models.CharField(max_length=100)
    archived=models.BooleanField(default=False)
    course=models.ForeignKey('academics.CourseRecord',on_delete=models.PROTECT,related_name='examinations')
    revision=models.PositiveIntegerField(default=1)
    payload=models.JSONField(default=dict)
    submitted_revision=models.PositiveIntegerField(null=True,blank=True)
    approved_revision=models.PositiveIntegerField(null=True,blank=True)
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='+')

    class Meta:
        constraints=[models.UniqueConstraint(fields=['course','external_id'],name='course_examination_identity')]

class ExaminationRevision(ImmutableRecord):
    examination=models.ForeignKey(CourseExamination,on_delete=models.PROTECT,related_name='history')
    number=models.PositiveIntegerField()
    payload=models.JSONField()
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['examination','number'],name='examination_revision_number')]

class ExaminationReview(ImmutableRecord):
    revision=models.ForeignKey(ExaminationRevision,on_delete=models.PROTECT,related_name='reviews')
    approved=models.BooleanField()
    comment=models.TextField(blank=True)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)

class DocumentIntake(Record):
    workspace=models.ForeignKey(RecordWorkspace,on_delete=models.PROTECT)
    source=models.ForeignKey('evidence.EvidenceVersion',on_delete=models.PROTECT)
    source_hash=models.CharField(max_length=64)
    kind=models.CharField(max_length=30)
    parser_version=models.CharField(max_length=40,default='bounded-local-v1')
    status=models.CharField(max_length=20,default='queued')
    attempts=models.PositiveIntegerField(default=0)
    lease_until=models.DateTimeField(null=True,blank=True)
    proposals=models.JSONField(default=dict)
    warnings=models.JSONField(default=list)
    expires_at=models.DateTimeField()
    committed_records=models.JSONField(default=list)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)


class DocumentIntakeCommit(ImmutableRecord):
    preview=models.OneToOneField(DocumentIntake,on_delete=models.PROTECT,related_name='receipt')
    confirmed_hash=models.CharField(max_length=64)
    record_ids=models.JSONField(default=list)
    created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
