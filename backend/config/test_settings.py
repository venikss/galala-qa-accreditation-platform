"""Explicit automated-test settings; never selected by application entrypoints."""
import os
os.environ.setdefault('DATABASE_ENGINE', 'sqlite')
os.environ.setdefault('DJANGO_SECRET_KEY', 'automated-tests-only-not-a-runtime-secret')
from .settings import *  # noqa: F403,F401
