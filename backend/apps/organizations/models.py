from django.conf import settings
from django.db import models
from backend.api.models import Record

class Faculty(Record):
    name = models.CharField(max_length=240)
    code = models.CharField(max_length=40, unique=True)
    def __str__(self): return self.name

class Program(Record):
    faculty = models.ForeignKey(Faculty, on_delete=models.PROTECT, related_name='programs')
    name = models.CharField(max_length=240)
    code = models.CharField(max_length=40)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['faculty', 'code'], name='program_faculty_code')]
    def __str__(self): return self.name

class Membership(Record):
    ROLES = [(r, r) for r in ('faculty_admin', 'program_admin', 'author', 'reviewer', 'viewer')]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    faculty = models.ForeignKey(Faculty, on_delete=models.PROTECT)
    program = models.ForeignKey(Program, on_delete=models.PROTECT, null=True, blank=True)
    role = models.CharField(max_length=30, choices=ROLES)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user','faculty','program','role'],condition=models.Q(program__isnull=False),name='membership_program_role'),
            models.UniqueConstraint(fields=['user','faculty','role'],condition=models.Q(program__isnull=True),name='membership_faculty_role'),
        ]
