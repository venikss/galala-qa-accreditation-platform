"""Create local configuration without fixed passwords or editing source templates."""
from pathlib import Path
import argparse
import secrets

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--admin', help='Optional administrator username')
args = parser.parse_args()
destination = root / '.env'
if destination.exists():
    raise SystemExit('.env already exists; it has been preserved.')
values = {
    'DJANGO_SECRET_KEY': secrets.token_hex(48), 'DJANGO_DEBUG': '1',
    'POSTGRES_PASSWORD': secrets.token_hex(24), 'RABBITMQ_PASSWORD': secrets.token_hex(24),
    'APP_PORT': '8080', 'GALALA_ADMIN_USERNAME': args.admin or '',
    'GALALA_ADMIN_PASSWORD': secrets.token_urlsafe(24) if args.admin else '',
    'GALALA_ADMIN_EMAIL': '',
}
destination.write_text('\n'.join(f'{key}={value}' for key,value in values.items())+'\n')
destination.chmod(0o600)
print('Created .env with private local secrets. It is excluded from Git and Docker builds.')
if args.admin:
    print('Administrator credentials are in .env. Change the initial password after sign-in.')
print('Start with: docker compose up --build -d')
