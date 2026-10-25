from backend.apps.records.models import WorkspaceRecord
from django.conf import settings
from django.db import models
from backend.api.models import Record

class KPIObservation(WorkspaceRecord):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='kpis', null=True, blank=True)
    code = models.CharField(max_length=100)
    title = models.CharField(max_length=300)
    unit = models.CharField(max_length=60, blank=True)
    baseline = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    target = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    actual = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    definition = models.TextField(blank=True)
    calculation = models.CharField(max_length=20,default='manual',choices=[('manual','manual'),('percentage','percentage')])
    formula_version = models.CharField(max_length=50,default='kpi-percentage/v1',editable=False)
    numerator = models.DecimalField(max_digits=18,decimal_places=4,null=True,blank=True)
    interpretation = models.TextField(blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')
    denominator = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    source = models.TextField(blank=True)
    period = models.CharField(max_length=100)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['workspace', 'code', 'period'],name='kpiobservation_workspace_identity'), models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False)), name='kpiobservation_one_owner'), models.UniqueConstraint(fields=['study','code','period','source_scope_key'], name='kpi_study_source_scope')]

class ImprovementAction(WorkspaceRecord):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='actions', null=True, blank=True)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, default='open', choices=[(r,r) for r in ('open','in_progress','completed','impact_verified')])
    target = models.TextField(blank=True)
    impact = models.TextField(blank=True)
    resources = models.TextField(blank=True)
    impact_evidence = models.JSONField(default=list,blank=True)
    impact_reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True,related_name='+')
    class Meta:
        constraints = [models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False)), name='improvementaction_one_owner')]


class SurveySummary(WorkspaceRecord):
    study = models.ForeignKey('studies.Study', on_delete=models.PROTECT, related_name='surveys', null=True, blank=True)
    title = models.CharField(max_length=300)
    audience = models.CharField(max_length=200)
    period = models.CharField(max_length=100)
    invited = models.PositiveIntegerField()
    responses = models.PositiveIntegerField()
    instrument_version = models.CharField(max_length=100,blank=True)
    limitations = models.TextField(blank=True)
    findings = models.TextField(blank=True)
    follow_up = models.TextField(blank=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=(models.Q(study__isnull=False,workspace__isnull=True)|models.Q(study__isnull=True,workspace__isnull=False)), name='surveysummary_one_owner')]

