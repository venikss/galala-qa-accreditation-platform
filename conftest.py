"""Safe defaults for automated tests; PostgreSQL CI settings take precedence."""
import os
os.environ.setdefault('DATABASE_ENGINE', 'sqlite')
os.environ.setdefault('DJANGO_SECRET_KEY', 'automated-tests-only-not-a-runtime-secret')
