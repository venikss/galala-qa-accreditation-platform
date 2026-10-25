from django.contrib import admin
from .models import StudySetupPolicy,RecordWorkspace,CourseDefinition,RecordRevision,RecordReview,StudyRecordLink,RecordSnapshot,LegacyRecordImport,StudyCollectionPlan,CollectionPlanConfirmation,AcademicImportPreview,AcademicImportCommit

@admin.register(StudySetupPolicy)
class PolicyAdmin(admin.ModelAdmin):
    list_display=('kind','framework','template','profile','enabled')

for model in (RecordWorkspace,CourseDefinition,RecordRevision,RecordReview,StudyRecordLink,RecordSnapshot,LegacyRecordImport,StudyCollectionPlan,CollectionPlanConfirmation,AcademicImportPreview,AcademicImportCommit):
    class Inspect(admin.ModelAdmin):
        def has_add_permission(self,request):return False
        def has_change_permission(self,request,obj=None):return False
        def has_delete_permission(self,request,obj=None):return False
    admin.site.register(model,Inspect)
