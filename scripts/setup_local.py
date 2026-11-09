"""Create local configuration without fixed passwords or editing source templates."""
from pathlib import Path
import argparse
import secrets

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--admin', help='Optional administrator username')
parser.add_argument('--no-demo', action='store_true', help='Start without the local role-demo accounts and sample records')
args = parser.parse_args()
admin = args.admin or ('galala-admin' if not args.no_demo else '')
destination = root / '.env'
if destination.exists():
    raise SystemExit('.env already exists; it has been preserved.')
values = {
    'DJANGO_SECRET_KEY': secrets.token_hex(48), 'DJANGO_DEBUG': '1',
    'POSTGRES_PASSWORD': secrets.token_hex(24), 'RABBITMQ_PASSWORD': secrets.token_hex(24),
    'APP_PORT': '8080', 'GALALA_ADMIN_USERNAME': admin,
    'GALALA_ADMIN_PASSWORD': secrets.token_urlsafe(24) if admin else '',
    'GALALA_ADMIN_EMAIL': '',
    'GALALA_SEED_ROLE_DEMO': '0' if args.no_demo else '1',
}
destination.write_text('\n'.join(f'{key}={value}' for key,value in values.items())+'\n')
destination.chmod(0o600)
print('Created .env with private local secrets. It is excluded from Git and Docker builds.')
if admin:
    print('Administrator credentials are in .env. Change the initial password after sign-in.')
print('Start with: docker compose up --build -d')
if not args.no_demo:
    print('Local demo accounts and starter data will be created on first startup. Then run: python3 scripts/demo_accounts.py')
