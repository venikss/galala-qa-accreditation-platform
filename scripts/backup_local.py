"""Create a private, consistent local database + media backup.

Requires --stop-app because application writes must be paused. PostgreSQL and
RabbitMQ stay running. Previously running application services are restarted even
if the backup fails. Run only against this project's Compose environment.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination',type=Path,help='New directory outside source control')
parser.add_argument('--stop-app',action='store_true',help='Acknowledge that local application services will briefly stop')
args=parser.parse_args()
if not args.stop_app:parser.error('A consistent backup requires --stop-app. It pauses local access and workers, then restores their running state.')
destination=args.destination.expanduser().resolve()
destination.mkdir(parents=True,exist_ok=False,mode=0o700)

def command(*parts,**kwargs):
    return subprocess.run(['docker','compose',*parts],cwd=root,check=True,**kwargs)

running=command('ps','--services','--status','running',capture_output=True,text=True).stdout.splitlines()
services=[x for x in ('proxy','scheduler','worker','converter','api') if x in running]
manifest={'schema':'galala-system-backup/v1','created_at':datetime.now(timezone.utc).isoformat(),'files':[],'app_services_paused':services}
try:
    if services:command('stop','--timeout','180',*services)
    for filename,parts in (
        ('database.dump',('exec','-T','db','pg_dump','-U','galala','-Fc','galala')),
        ('private-media.tar.gz',('run','--rm','--no-deps','-T','--entrypoint','tar','api','-C','/app/media','-czf','-','.')),
    ):
        path=destination/filename
        with path.open('xb') as stream:
            path.chmod(0o600)
            command(*parts,stdout=stream)
        digest=hashlib.sha256()
        with path.open('rb') as stream:
            while chunk:=stream.read(1024*1024):digest.update(chunk)
        manifest['files'].append({'path':filename,'size':path.stat().st_size,'sha256':digest.hexdigest()})
    metadata=destination/'manifest.json'
    metadata.write_text(json.dumps(manifest,indent=2)+'\n');metadata.chmod(0o600)
    print(f'Backup completed: {destination}')
    print('Keep it private. These files contain confidential records and are not encrypted.')
finally:
    if services:command('start',*reversed(services))
