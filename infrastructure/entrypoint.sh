#!/bin/sh
set -eu
if [ "${1:-api}" = "api" ]; then
  python manage.py migrate --noinput
  python manage.py seed_platform
  exec gunicorn backend.config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" --workers "${WEB_WORKERS:-2}" \
    --timeout 60 --access-logfile - --error-logfile -
fi
exec "$@"
