from django.urls import path
from backend.apps.publishing.views import ExportCancelView, BackupRestoreView, ExportDetailView, ExportDownloadView, ExportListCreateView, TemplateRegistryView,ExportEvidenceView

urlpatterns = [
    path("", ExportListCreateView.as_view(), name="export-list"),
    path("restore/", BackupRestoreView.as_view(), name="backup-restore"),
    path("templates/", TemplateRegistryView.as_view(), name="export-templates"),
    path("<uuid:pk>/", ExportDetailView.as_view(), name="export-detail"),
    path("<uuid:pk>/cancel/", ExportCancelView.as_view(), name="export-cancel"),
    path("<uuid:pk>/evidence/",ExportEvidenceView.as_view(),name='export-evidence'),
    path("<uuid:pk>/download/", ExportDownloadView.as_view(), name="export-download"),
]
