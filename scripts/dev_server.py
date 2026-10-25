"""Run the API locally with .env loaded; Compose remains the full-service runtime."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--port', type=int, default=8000)
parser.add_argument('--eager', action='store_true', help='Execute document jobs inline for local debugging only')
parser.add_argument('--postgres-check', action='store_true', help='Use the isolated integration database on localhost:55432')
args = parser.parse_args()
env = os.environ.copy()
for key, value in dotenv_values(root / '.env').items():
    if value is not None: env.setdefault(key, value)
env.setdefault('DJANGO_DEBUG', '1')
env.setdefault('PASSWORD_RESET_BASE_URL','http://localhost:5173')
env.setdefault('CSRF_TRUSTED_ORIGINS', 'http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:8000,http://localhost:8000')
if args.postgres_check:
    env['DATABASE_URL'] = f"postgresql://galala:{env['POSTGRES_PASSWORD']}@127.0.0.1:55432/galala"
elif 'DATABASE_URL' not in env:
    env['DATABASE_ENGINE'] = 'sqlite'
env['DJANGO_SETTINGS_MODULE'] = 'backend.config.settings'
if args.eager: env['CELERY_TASK_ALWAYS_EAGER'] = 'true'
for command in [['migrate', '--noinput'], ['seed_platform']]:
    subprocess.run([sys.executable, str(root/'manage.py'), *command], env=env, cwd=root, check=True)
os.execve(sys.executable, [sys.executable, str(root/'manage.py'), 'runserver', f'127.0.0.1:{args.port}', '--noreload'], env)
