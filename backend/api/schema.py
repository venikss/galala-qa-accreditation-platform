"""Explicit schemas for non-model session and document endpoints."""
from rest_framework import serializers
from drf_spectacular.utils import extend_schema, extend_schema_view, inline_serializer, OpenApiTypes

UserSession = inline_serializer(name='UserSession', fields={
    'id':serializers.UUIDField(), 'username':serializers.CharField(),
    'first_name':serializers.CharField(), 'last_name':serializers.CharField(),
    'is_staff':serializers.BooleanField(), 'is_superuser':serializers.BooleanField(required=False), 'email':serializers.EmailField(allow_blank=True,required=False), 'memberships':serializers.ListField(child=serializers.DictField()),
})

def configure_schema():
    from backend.api import views
    from backend.api.serializers import StudySerializer, EvidenceVersionSerializer, DatasetSerializer, ActionSerializer
    from backend.compat import LegacyCourseGenerateView
    from backend.apps.publishing import views as publishing
    from backend.apps.publishing.serializers import ExportRequestSerializer, ExportJobSerializer
    views.CsrfView = extend_schema_view(get=extend_schema(responses=inline_serializer(name='CsrfSession',fields={'csrfToken':serializers.CharField()})))(views.CsrfView)
    views.LoginView = extend_schema_view(post=extend_schema(request=inline_serializer(name='LoginCredentials',fields={'username':serializers.CharField(),'password':serializers.CharField(write_only=True)}),responses=UserSession))(views.LoginView)
    views.MeView = extend_schema_view(get=extend_schema(responses=UserSession))(views.MeView)
    views.LogoutView = extend_schema_view(post=extend_schema(request=None,responses={204:None}))(views.LogoutView)
    for view in [views.HealthView,views.CatalogView,views.LegacyFrameworkView,publishing.TemplateRegistryView]:
        extend_schema_view(get=extend_schema(responses=OpenApiTypes.OBJECT))(view)
    extend_schema_view(post=extend_schema(exclude=True))(LegacyCourseGenerateView)
    extend_schema_view(get=extend_schema(operation_id='exports_list',responses=ExportJobSerializer(many=True)),post=extend_schema(request=ExportRequestSerializer,responses={202:ExportJobSerializer}))(publishing.ExportListCreateView)
    extend_schema_view(get=extend_schema(operation_id='exports_retrieve',responses=ExportJobSerializer))(publishing.ExportDetailView)
    extend_schema_view(get=extend_schema(responses=OpenApiTypes.BINARY))(publishing.ExportDownloadView)
    extend_schema_view(post=extend_schema(request=None,responses=ExportJobSerializer))(publishing.ExportCancelView)
    extend_schema_view(post=extend_schema(request=None,responses={201:OpenApiTypes.OBJECT}))(publishing.ExportEvidenceView)
    extend_schema_view(post=extend_schema(request=inline_serializer(name='RestoreRequest',fields={'file':serializers.FileField(),'faculty':serializers.UUIDField(),'program':serializers.UUIDField(required=False,allow_null=True),'title':serializers.CharField(),'academic_year':serializers.CharField(),'cycle':serializers.CharField()}),responses={201:OpenApiTypes.OBJECT}))(publishing.BackupRestoreView)

    revision = inline_serializer(name='RevisionEntry',fields={'id':serializers.UUIDField(),'number':serializers.IntegerField(),'payload':serializers.JSONField(),'created_by':serializers.UUIDField(),'created_at':serializers.DateTimeField()})
    for view in (views.ResponseViewSet,views.CourseViewSet,views.SectionViewSet,views.DatasetViewSet):
        extend_schema_view(history=extend_schema(responses=revision.__class__(many=True)))(view)
    extend_schema_view(
        download=extend_schema(responses=OpenApiTypes.BINARY),
        versions=extend_schema(request={'multipart/form-data':inline_serializer(name='EvidenceUpload',fields={'file':serializers.FileField()})},responses={201:EvidenceVersionSerializer}),
        rescan=extend_schema(request=inline_serializer(name='RescanRequest',fields={'version':serializers.UUIDField(required=False)}),responses=EvidenceVersionSerializer),
    )(views.EvidenceViewSet)
    extend_schema_view(approve=extend_schema(request=None,responses=DatasetSerializer))(views.DatasetViewSet)
    extend_schema_view(verify_impact=extend_schema(request=None,responses=ActionSerializer))(views.ActionViewSet)
    readiness=inline_serializer(name='ReadinessReport',fields={
        'collection':serializers.JSONField(),
        'study_id':serializers.UUIDField(),'revision':serializers.IntegerField(),'total':serializers.IntegerField(),'ready_count':serializers.IntegerField(),'ready':serializers.BooleanField(),
        'missing_sections':serializers.ListField(child=serializers.CharField()),'unreviewed_or_stale_datasets':serializers.ListField(child=serializers.UUIDField()),
        'indicators':inline_serializer(name='IndicatorReadiness',many=True,fields={'indicator_id':serializers.CharField(),'ready':serializers.BooleanField(),'compliance':serializers.CharField(),'missing':serializers.ListField(child=serializers.CharField())}),
    })
    extend_schema_view(
        readiness=extend_schema(responses=readiness),
        academic_summary=extend_schema(responses=OpenApiTypes.OBJECT),
        snapshot=extend_schema(request=None,responses=OpenApiTypes.OBJECT),
        snapshots=extend_schema(responses=inline_serializer(name='SnapshotSummary',many=True,fields={'id':serializers.UUIDField(),'revision':serializers.IntegerField(),'content_hash':serializers.CharField(),'approved':serializers.BooleanField(),'created_by':serializers.UUIDField(),'created_at':serializers.DateTimeField()})),
        submit=extend_schema(request=None,responses=StudySerializer),amend=extend_schema(request=None,responses=StudySerializer),
        approve=extend_schema(request=inline_serializer(name='ApprovalComment',fields={'comment':serializers.CharField(required=False,allow_blank=True)}),responses=inline_serializer(name='ApprovedSnapshot',fields={'snapshot':serializers.UUIDField(),'revision':serializers.IntegerField(),'content_hash':serializers.CharField(),'status':serializers.CharField()})),
        backup=extend_schema(responses=OpenApiTypes.OBJECT),
        import_metadata=extend_schema(request=inline_serializer(name='MetadataImport',fields={'payload':serializers.JSONField()}),responses=OpenApiTypes.OBJECT),
    )(views.StudyViewSet)
