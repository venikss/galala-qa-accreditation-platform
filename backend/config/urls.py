from backend.apps.records.views import WorkspaceViewSet,StudyRecordsViewSet,StudySetupViewSet,CollectionPlanViewSet,SelectionDetailViewSet
from django.contrib import admin
from django.urls import path, include, re_path
from rest_framework.routers import DefaultRouter
from backend.api import views
from backend.compat import LegacyCourseGenerateView
from backend.web import frontend
from drf_spectacular.views import SpectacularAPIView
from backend.api.schema import configure_schema

configure_schema()
from backend.apps.identity import views as identity_views

router=DefaultRouter()
for prefix,view,basename in [
    ('users',views.UserViewSet,'user'), ('notifications',identity_views.NotificationViewSet,'notification'), ('faculties',views.FacultyViewSet,'faculty'),
    ('programs',views.ProgramViewSet,'program'), ('memberships',views.MembershipViewSet,'membership'),
    ('frameworks',views.FrameworkViewSet,'framework'), ('templates',views.TemplateViewSet,'template'),
    ('study-setup',StudySetupViewSet,'study-setup'), ('record-workspaces',WorkspaceViewSet,'record-workspace'),
    ('studies',views.StudyViewSet,'study'), ('assignments',views.AssignmentViewSet,'assignment'), ('applicability',views.ApplicabilityViewSet,'applicability'),
    ('responses',views.ResponseViewSet,'response'), ('evidence',views.EvidenceViewSet,'evidence'),
    ('waivers',views.WaiverViewSet,'waiver'),
    ('evidence-links',views.EvidenceLinkViewSet,'evidence-link'), ('courses',views.CourseViewSet,'course'), ('datasets',views.DatasetViewSet,'dataset'),
    ('sections',views.SectionViewSet,'section'), ('reviews',views.ReviewViewSet,'review'),
    ('kpis',views.KPIViewSet,'kpi'), ('actions',views.ActionViewSet,'action'),
    ('surveys',views.SurveyViewSet,'survey'), ('audit',views.AuditViewSet,'audit'),
]: router.register(prefix,view,basename=basename)

urlpatterns=[
    path('admin/',admin.site.urls),
    path('api/v1/studies/<uuid:study_pk>/records/',StudyRecordsViewSet.as_view({'get':'list','post':'create'})),
    path('api/v1/studies/<uuid:study_pk>/records/<uuid:pk>/',SelectionDetailViewSet.as_view({'get':'retrieve','delete':'destroy'})),
    path('api/v1/studies/<uuid:study_pk>/collection-plan/',CollectionPlanViewSet.as_view({'get':'retrieve','put':'update'})),
    path('api/v1/studies/<uuid:study_pk>/collection-plan/confirm/',CollectionPlanViewSet.as_view({'post':'confirm'})),
    path('api/v1/schema/', SpectacularAPIView.as_view(), name='api-schema'),
    path('api/generate/<str:kind>',LegacyCourseGenerateView.as_view()),
    path('api/generate/<str:kind>/',LegacyCourseGenerateView.as_view()),
    path('api/health',views.HealthView.as_view()), path('api/v1/health/',views.HealthView.as_view()),
    path('api/v1/auth/profile/',identity_views.ProfileView.as_view()),
    path('api/v1/auth/password/change/',identity_views.PasswordChangeView.as_view()),
    path('api/v1/auth/password/reset/',identity_views.PasswordResetRequestView.as_view()),
    path('api/v1/auth/password/reset/confirm/',identity_views.PasswordResetConfirmView.as_view()),
    path('api/v1/notification-preferences/',identity_views.PreferenceView.as_view()),
    path('api/v1/auth/csrf/',views.CsrfView.as_view()), path('api/v1/auth/login/',views.LoginView.as_view()),
    path('api/v1/auth/logout/',views.LogoutView.as_view()), path('api/v1/auth/me/',views.MeView.as_view()),
    path('api/v1/catalogs/',views.CatalogView.as_view()),
    path('api/qa/frameworks/<str:framework_type>',views.LegacyFrameworkView.as_view()),
    path('api/v1/exports/',include('backend.apps.publishing.urls')),
    path('api/v1/',include(router.urls)),
]

urlpatterns += [re_path(r'^(?P<path>.*)$',frontend)]
