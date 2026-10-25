"""Local-first settings. Production secrets and services are configured by environment."""
import os
from pathlib import Path
from urllib.parse import urlparse, unquote
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parents[2]
DEBUG = os.getenv('DJANGO_DEBUG', 'false').lower() in ('true', '1')
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if os.getenv('DATABASE_ENGINE') == 'sqlite' or DEBUG or 'test' in __import__('sys').argv:
        SECRET_KEY = 'local-test-only-do-not-deploy-this-key'
    else:
        raise ImproperlyConfigured('DJANGO_SECRET_KEY is required outside explicit local/test mode')
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1],testserver').split(',')
INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
    'rest_framework',
    'drf_spectacular',
] + [f'backend.apps.{name}' for name in (
    'identity', 'organizations', 'frameworks', 'studies', 'evidence', 'academics',
    'selfstudy', 'reviews', 'improvement', 'audit', 'publishing', 'records',
)]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware', 'whitenoise.middleware.WhiteNoiseMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'backend.config.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [], 'APP_DIRS': True,
              'OPTIONS': {'context_processors': ['django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth', 'django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'backend.config.wsgi.application'
ASGI_APPLICATION = 'backend.config.asgi.application'
DATABASE_URL = os.getenv('DATABASE_URL', '')
if DATABASE_URL:
    parsed = urlparse(DATABASE_URL)
    if parsed.scheme not in ('postgres', 'postgresql'):
        raise ImproperlyConfigured('DATABASE_URL must use PostgreSQL')
    DATABASES = {'default': {'ENGINE': 'django.db.backends.postgresql', 'NAME': unquote(parsed.path.lstrip('/')),
        'USER': unquote(parsed.username or ''), 'PASSWORD': unquote(parsed.password or ''),
        'HOST': parsed.hostname or 'db', 'PORT': parsed.port or 5432, 'CONN_MAX_AGE': 60}}
elif os.getenv('DATABASE_ENGINE') == 'sqlite' or 'test' in __import__('sys').argv:
    (BASE_DIR/'var').mkdir(exist_ok=True)
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': os.getenv('SQLITE_PATH', str(BASE_DIR/'var'/'development.sqlite3'))}}
else:
    DATABASES = {'default': {'ENGINE': 'django.db.backends.postgresql', 'NAME': os.getenv('POSTGRES_DB', 'galala'),
        'USER': os.getenv('POSTGRES_USER', 'galala'), 'PASSWORD': os.getenv('POSTGRES_PASSWORD', ''),
        'HOST': os.getenv('POSTGRES_HOST', 'db'), 'PORT': os.getenv('POSTGRES_PORT', '5432')}}
AUTH_USER_MODEL = 'identity.User'
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS':{'min_length':12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Cairo'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'var' / 'static'
MEDIA_ROOT = Path(os.getenv('MEDIA_ROOT', os.getenv('PRIVATE_MEDIA_ROOT', str(BASE_DIR / 'var' / 'private-media'))))
# Private media is intentionally never registered as a public URL.
STORAGES = {'default': {'BACKEND': os.getenv('STORAGE_BACKEND', 'django.core.files.storage.FileSystemStorage')},
            'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
CSRF_TRUSTED_ORIGINS = [v for v in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if v]
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
DATA_UPLOAD_MAX_MEMORY_SIZE = 30 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
MAX_EVIDENCE_BYTES = int(os.getenv('MAX_EVIDENCE_BYTES', 25 * 1024 * 1024))
CLAMAV_HOST = os.getenv('CLAMAV_HOST', 'clamav')
CLAMAV_PORT = int(os.getenv('CLAMAV_PORT', '3310'))
CLAMAV_TIMEOUT = int(os.getenv('CLAMAV_TIMEOUT', '15'))
REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.UserRateThrottle', 'rest_framework.throttling.AnonRateThrottle'],
    'DEFAULT_THROTTLE_RATES': {'user': '600/min', 'anon': '60/min', 'login': '10/min'},
    'EXCEPTION_HANDLER': 'backend.api.exceptions.exception_handler',
    'TEST_REQUEST_DEFAULT_FORMAT': 'json',
}
SPECTACULAR_SETTINGS = {'TITLE': 'Galala Quality Assurance API', 'VERSION': '1.0.0',
                        'ENUM_NAME_OVERRIDES': {'FrameworkTypeEnum':['institutional','program'],'AcademicDatasetKindEnum':['profile','team','students','staff','resources','program_specification','program_report','qualification_description','curriculum_mapping','attainment','course_catalog','course_policy'],'CourseStageEnum':['specification','complete_file'],'DocumentIntakeKindEnum':['program_specification','course_catalog','course_specification','schedule','grades']}, 'COMPONENT_SPLIT_REQUEST': True, 'SERVE_PERMISSIONS': ['rest_framework.permissions.IsAdminUser']}
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'amqp://guest:guest@rabbitmq:5672//')
CELERY_TASK_SERIALIZER = 'json'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
# RabbitMQ 4 rejects transient nonexclusive control/event queues by default.
CELERY_CONTROL_QUEUE_EXCLUSIVE = True
CELERY_EVENT_QUEUE_EXCLUSIVE = True
CELERY_WORKER_CANCEL_LONG_RUNNING_TASKS_ON_CONNECTION_LOSS = True
CELERY_TASK_SOFT_TIME_LIMIT = 300
CELERY_TASK_TIME_LIMIT = 360
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', 'false').lower() in ('true','1')

CELERY_BROKER_CONNECTION_TIMEOUT = 2
CELERY_BROKER_TRANSPORT_OPTIONS = {'connect_timeout': 2}
CELERY_TASK_ROUTES = {'backend.apps.publishing.tasks.render_export': {'queue': 'documents'}}
CELERY_BEAT_SCHEDULE = {
    'recover-exports': {'task': 'backend.apps.publishing.tasks.recover_exports', 'schedule': 60.0},
    'recover-document-intake': {'task':'backend.apps.records.tasks.recover_document_intakes','schedule':60.0},
    'recover-evidence-scans': {'task': 'backend.apps.evidence.tasks.reconcile_pending_scans', 'schedule': 60.0},
}

# Development email stays in private local storage unless a transport is explicitly configured.
EMAIL_BACKEND=os.getenv('EMAIL_BACKEND','django.core.mail.backends.filebased.EmailBackend')
EMAIL_FILE_PATH=MEDIA_ROOT/'mailbox'
EMAIL_HOST=os.getenv('EMAIL_HOST','localhost')
EMAIL_PORT=int(os.getenv('EMAIL_PORT','25'))
EMAIL_HOST_USER=os.getenv('EMAIL_HOST_USER','')
EMAIL_HOST_PASSWORD=os.getenv('EMAIL_HOST_PASSWORD','')
EMAIL_USE_TLS=os.getenv('EMAIL_USE_TLS','false').lower() in ('1','true')
EMAIL_TIMEOUT=15
DEFAULT_FROM_EMAIL=os.getenv('DEFAULT_FROM_EMAIL','Galala QA <qa@localhost>')
PASSWORD_RESET_BASE_URL=os.getenv('PASSWORD_RESET_BASE_URL','http://localhost:8080')
PASSWORD_RESET_TIMEOUT=3600
CELERY_BEAT_SCHEDULE.update({
    'recover-notification-emails':{'task':'backend.apps.identity.tasks.recover_emails','schedule':60.0},
    'deadline-reminders':{'task':'backend.apps.identity.tasks.deadline_reminders','schedule':3600.0},
})
