"""Restore a private system backup into disposable Docker resources and verify integrity.

Never overwrites existing databases or volumes. No published ports, external
services or browser. Only resources created by this invocation are removed.
"""
import argparse,hashlib,json,secrets,subprocess,tempfile,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('backup',type=Path)
parser.add_argument('--output',type=Path,default=ROOT/'var/verification/restore-drill.json')
args=parser.parse_args();backup=args.backup.expanduser().resolve()
manifest=json.loads((backup/'manifest.json').read_text())
if manifest.get('schema')!='galala-system-backup/v1':raise SystemExit('Unsupported backup manifest.')
expected={'database.dump','private-media.tar.gz'}
if {r['path'] for r in manifest['files']}!=expected:raise SystemExit('Unexpected backup file inventory.')
for item in manifest['files']:
    path=backup/item['path'];digest=hashlib.sha256()
    with path.open('rb') as stream:
        while chunk:=stream.read(1024*1024):digest.update(chunk)
    if path.stat().st_size!=item['size'] or digest.hexdigest()!=item['sha256']:raise SystemExit('Backup integrity verification failed.')

tag='galala-restore-'+secrets.token_hex(5);network=tag+'-net';volume=tag+'-media';database=tag+'-db';created=[]
def run(*command,**kwargs):return subprocess.run(command,cwd=ROOT,check=True,capture_output=True,text=True,**kwargs)
results={'backup_checksums':True,'isolated_resources':True,'published_ports':False}
try:
    run('docker','network','create','--internal',network);created.append(('network',network))
    run('docker','volume','create',volume);created.append(('volume',volume))
    with tempfile.TemporaryDirectory(prefix='galala-restore-env-') as temporary:
        env=Path(temporary)/'runtime.env';password=secrets.token_urlsafe(32)
        env.touch(mode=0o600);env.write_text(f'POSTGRES_DB=galala\nPOSTGRES_USER=galala\nPOSTGRES_PASSWORD={password}\nDATABASE_URL=postgresql://galala:{password}@{database}:5432/galala\nDJANGO_SECRET_KEY={secrets.token_urlsafe(48)}\nDJANGO_DEBUG=1\nMEDIA_ROOT=/app/media\n')
        run('docker','run','-d','--name',database,'--network',network,'--env-file',str(env),'-v',str(backup)+':/backup:ro','postgres:17-alpine');created.append(('container',database))
        for _ in range(40):
            if subprocess.run(['docker','exec',database,'pg_isready','-U','galala','-d','galala'],capture_output=True).returncode==0:break
            time.sleep(1)
        else:raise RuntimeError('Isolated recovery database did not become ready.')
        run('docker','exec',database,'pg_restore','-U','galala','-d','galala','--no-owner','--no-acl','/backup/database.dump')
        query="COPY (SELECT 'study' AS kind,id,content_hash FROM studies_studysnapshot UNION ALL SELECT 'record' AS kind,id,content_hash FROM records_recordsnapshot ORDER BY kind,id) TO STDOUT"
        before=run('docker','exec',database,'psql','-U','galala','-d','galala','-c',query).stdout
        common=['docker','run','--rm','--network',network,'--env-file',str(env),'-v',volume+':/app/media']
        extract="import os,tarfile;from pathlib import Path;root=Path('/app/media');tarfile.open('/backup/private-media.tar.gz','r:gz').extractall(root,filter='data');[(os.chown(p,10001,10001)) for p in [root,*root.rglob('*')]]"
        run(*common,'-u','0:0','-v',str(backup)+':/backup:ro','--entrypoint','python','galala-qa-api','-c',extract)
        run(*common,'--entrypoint','python','galala-qa-api','manage.py','migrate','--noinput')
        run(*common,'--entrypoint','python','galala-qa-api','manage.py','check')
        verify="""import hashlib,json,os;from pathlib import Path
from backend.apps.evidence.models import EvidenceVersion
from backend.apps.publishing.models import ExportJob
from backend.apps.studies.models import StudySnapshot
from backend.apps.records.models import RecordSnapshot
counts={'evidence_versions':0,'artifacts':0,'snapshots':StudySnapshot.objects.count(),'record_snapshots':RecordSnapshot.objects.count()}
for item in EvidenceVersion.objects.all():
 with item.file.open('rb') as stream:raw=stream.read()
 assert len(raw)==item.size and hashlib.sha256(raw).hexdigest()==item.sha256,'Restored evidence integrity mismatch'
 counts['evidence_versions']+=1
for job in ExportJob.objects.filter(status='succeeded').exclude(artifact=''):
 with job.artifact.open('rb') as stream:raw=stream.read()
 assert len(raw)==job.artifact_size and hashlib.sha256(raw).hexdigest()==job.artifact_sha256,'Restored artifact integrity mismatch'
 counts['artifacts']+=1
p=Path('/app/media/recovery-permission-check');p.write_text('isolated synthetic permission check');p.unlink();assert os.getuid()==10001
counts['nonroot_storage_write']=True
print('RECOVERY_RESULT='+json.dumps(counts))"""
        output=run(*common,'--entrypoint','python','galala-qa-api','manage.py','shell','-c',verify).stdout
        result=json.loads(next(line.split('=',1)[1] for line in output.splitlines() if line.startswith('RECOVERY_RESULT=')))
        after=run('docker','exec',database,'psql','-U','galala','-d','galala','-c',query).stdout
        if before!=after:raise RuntimeError('Snapshot identities or hashes changed during recovery migration.')
        results.update(result,snapshot_identities_and_hashes_preserved=True,migrations_and_system_checks=True)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))
finally:
    for kind,name in reversed(created):
        command=['docker',kind,'rm']+(['-f'] if kind=='container' else [])+[name]
        subprocess.run(command,cwd=ROOT,capture_output=True)
