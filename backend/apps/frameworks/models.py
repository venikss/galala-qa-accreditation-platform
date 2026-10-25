from django.db import models
from backend.api.models import ImmutableRecord

class SourceDocument(ImmutableRecord):
    name = models.CharField(max_length=300)
    source_path = models.CharField(max_length=500)
    sha256 = models.CharField(max_length=64)
    edition = models.CharField(max_length=100, blank=True)
    verified = models.BooleanField(default=False)
    def __str__(self):
        from .presentation import template_display_name
        return template_display_name('', self.name)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['source_path', 'sha256'], name='source_path_hash')]

class FrameworkVersion(ImmutableRecord):
    key = models.CharField(max_length=100)
    type = models.CharField(max_length=30, choices=[('program','program'), ('institutional','institutional')])
    version = models.CharField(max_length=100)
    title = models.CharField(max_length=300)
    catalog = models.JSONField()
    source_hash = models.CharField(max_length=64)
    source = models.ForeignKey(SourceDocument, on_delete=models.PROTECT, null=True)
    def __str__(self):
        return self.title
    class Meta:
        constraints = [models.UniqueConstraint(fields=['key', 'source_hash'], name='framework_source_version')]

class TemplateVersion(ImmutableRecord):
    key = models.CharField(max_length=100)
    name = models.CharField(max_length=300)
    version = models.CharField(max_length=100)
    source = models.ForeignKey(SourceDocument, on_delete=models.PROTECT)
    source_path = models.CharField(max_length=500)
    sha256 = models.CharField(max_length=64)
    rules = models.JSONField(default=dict)
    @property
    def display_name(self):
        from .presentation import template_display_name
        return template_display_name(self.key, self.name)
    def __str__(self):
        return self.display_name
    class Meta:
        constraints = [models.UniqueConstraint(fields=['key', 'sha256'], name='template_source_version')]
