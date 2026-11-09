"""Export this local Docker installation's generated demo logins to private files."""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'var/demo')
    args = parser.parse_args()
    reader = "from pathlib import Path; from django.conf import settings; print((Path(settings.MEDIA_ROOT)/'.role-demo-accounts.json').read_text())"
    result = subprocess.run(['docker', 'compose', 'exec', '-T', 'api', 'python', '-c', reader], cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit('Demo login file is unavailable. Start the local demo-enabled stack first. Existing installations keep their original passwords; no accounts were changed.')
    try:
        data = json.loads(result.stdout)
        accounts = data['accounts']
        if len(accounts) != 7 or any(not isinstance(a.get('username'),str) or not isinstance(a.get('password'),str) for a in accounts):
            raise ValueError('Invalid account manifest')
    except (ValueError,KeyError,TypeError):
        raise SystemExit('The demo login manifest is invalid. No existing accounts or passwords were changed.')
    args.output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    def private_write(name, content):
        path = args.output_dir / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(content)
    private_write('demo-accounts.json', json.dumps(data, indent=2) + '\n')
    table = '# Local demo accounts\n\nOpen http://localhost:8080 in separate private windows for different roles.\nPasswords are generated for this installation; they are not shared through Git.\n\n| Username | Password | Role | Faculty / program |\n| --- | --- | --- | --- |\n'
    def escape(value):return str(value).replace('|', '\\|').replace('\n',' ')
    for account in accounts:
        table += '| ' + ' | '.join(escape(value) for value in [account['username'],account['password'],account['role'],account['faculty']+' / '+account['program']]) + ' |\n'
    table += '\nSynthetic starter data: two demo colleges, two programs, three draft courses and one standard-owner study. Course drafts need academic content and reviewed sources before stage submission.\n'
    private_write('demo-accounts.md', table)
    print('Saved private demo login details to ' + str(args.output_dir / 'demo-accounts.md'))


if __name__ == '__main__':
    main()
