"""Run synthetic HTTP/worker/load checks in disposable local Docker resources.

Requires this project's healthy Compose db, rabbitmq and clamav plus rebuilt
api/converter images and bootstrap credentials in .env. No browser is opened;
main application rows and media are untouched. Temporary resources are removed.
"""
import argparse,hashlib,json,os,secrets,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.parse import quote
import httpx
from dotenv import dotenv_values
parser=argparse.ArgumentParser(description=__doc__);modes=parser.add_mutually_exclusive_group();modes.add_argument('--product-only',action='store_true',help='Check accounts, notifications, intake and queued program reports only');modes.add_argument('--seed-latest-demo',action='store_true',help='Rehearse the LATEST FILES test seed in disposable resources');options=parser.parse_args()
ROOT=Path(__file__).resolve().parents[1];tag='galala-check-'+secrets.token_hex(4);database=tag.replace('-','_');vhost=tag;volume=tag+'-media';containers=[];made_db=False;made_vhost=False;made_volume=False
values=dotenv_values(ROOT/'.env')
for key in ('POSTGRES_PASSWORD','RABBITMQ_PASSWORD','GALALA_ADMIN_USERNAME','GALALA_ADMIN_PASSWORD'):
    if not values.get(key):raise SystemExit(f'Missing local configuration: {key}')
def run(*cmd,**kw):return subprocess.run(cmd,cwd=ROOT,check=True,capture_output=True,text=True,**kw)
def compose(*cmd):return run('docker','compose',*cmd)
try:
    compose('exec','-T','db','createdb','-U','galala',database);made_db=True
    compose('exec','-T','rabbitmq','rabbitmqctl','add_vhost',vhost);made_vhost=True
    compose('exec','-T','rabbitmq','rabbitmqctl','set_permissions','-p',vhost,'galala','.*','.*','.*')
    run('docker','volume','create',volume);made_volume=True
    with tempfile.TemporaryDirectory(prefix='galala-check-private-') as temporary:
        env=Path(temporary)/'runtime.env';env.touch(mode=0o600)
        config={'DJANGO_SECRET_KEY':secrets.token_urlsafe(48),'DJANGO_DEBUG':'1','DJANGO_ALLOWED_HOSTS':'localhost,127.0.0.1,testserver','CSRF_TRUSTED_ORIGINS':'http://127.0.0.1:18080','DATABASE_URL':f'postgresql://galala:{quote(values["POSTGRES_PASSWORD"],safe="")}@db:5432/{database}','CELERY_BROKER_URL':f'amqp://galala:{quote(values["RABBITMQ_PASSWORD"],safe="")}@rabbitmq:5672/{vhost}','EMAIL_BACKEND':'django.core.mail.backends.filebased.EmailBackend','PASSWORD_RESET_BASE_URL':'http://127.0.0.1:18080','MEDIA_ROOT':'/app/media','EVIDENCE_SCAN_MODE':'clamav','CLAMAV_HOST':'clamav','CLAMAV_PORT':'3310',**{k:values[k] for k in ('GALALA_ADMIN_USERNAME','GALALA_ADMIN_PASSWORD')}}
        env.write_text('\n'.join(f'{k}={v}' for k,v in config.items())+'\n')
        common=['docker','run','-d','--network','galala-qa_default','--env-file',str(env),'-v',volume+':/app/media']
        for name,image,args in [('api','galala-qa-api',['-p','127.0.0.1:18080:8000']),('worker','galala-qa-api',[]),('converter','galala-qa-converter',[])]:
            container=tag+'-'+name;containers.append(container);command=[]
            if name!='api':command=['celery','-A','backend.config.celery','worker','--loglevel=warning','--concurrency=1','--queues='+('documents' if name=='converter' else 'celery'),'--hostname='+name+'@%h']
            run(*common,'--name',container,*args,image,*command)
            if name=='api':
                for _ in range(120):
                    try:
                        if httpx.get('http://127.0.0.1:18080/api/v1/health/',timeout=2).status_code==200:break
                    except httpx.TransportError:pass
                    time.sleep(1)
                else:raise RuntimeError('Isolated API did not become healthy.')
        scripts=[('verify_record_workflow.py',[]),('verify_collection_workflow.py',['--port','18080']),('verify_program_intake.py',[]),('verify_accounts_notifications.py',[]),('verify_local_api.py',[]),('loadcheck_local.py',[])]
        if options.product_only:scripts=[item for item in scripts if item[0] in ('verify_program_intake.py','verify_accounts_notifications.py')]
        if options.seed_latest_demo:scripts=[('seed_latest_demo.py',['--base-url','http://127.0.0.1:18080'])]
        for script,script_args in scripts:
            print('Running '+script,flush=True)
            subprocess.run([sys.executable,str(ROOT/'scripts'/script),*script_args],cwd=ROOT,check=True,env={**os.environ,'GALALA_VERIFY_CONTAINER':tag+'-api'})
        # Pause only this invocation's disposable writers, then back up its populated data.
        run('docker','stop','--time','120',*containers)
        backup=ROOT/'var/backups'/('synthetic-recovery-'+tag);backup.mkdir(mode=0o700)
        files=[]
        for name,command in [('database.dump',['docker','compose','exec','-T','db','pg_dump','-U','galala','-Fc',database]),('private-media.tar.gz',['docker','run','--rm','-v',volume+':/app/media:ro','--entrypoint','tar','galala-qa-api','-C','/app/media','-czf','-','.'])]:
            target=backup/name
            with target.open('xb') as output:
                target.chmod(0o600);subprocess.run(command,cwd=ROOT,stdout=output,check=True)
            files.append({'path':name,'size':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        manifest=backup/'manifest.json';manifest.write_text(json.dumps({'schema':'galala-system-backup/v1','synthetic_only':True,'files':files},indent=2)+'\n');manifest.chmod(0o600)
        print('Rehearsing populated synthetic system recovery',flush=True)
        restore_result='restore-drill-latest-seed.json' if options.seed_latest_demo else 'restore-drill-product.json' if options.product_only else 'restore-drill-populated.json'
        subprocess.run([sys.executable,str(ROOT/'scripts/rehearse_restore.py'),str(backup),'--output',str(ROOT/'var/verification'/restore_result)],cwd=ROOT,check=True)
        print('Isolated real-service qualification completed.',flush=True)
finally:
    for container in reversed(containers):subprocess.run(['docker','rm','-f',container],cwd=ROOT,capture_output=True)
    if made_volume:subprocess.run(['docker','volume','rm',volume],cwd=ROOT,capture_output=True)
    if made_vhost:subprocess.run(['docker','compose','exec','-T','rabbitmq','rabbitmqctl','delete_vhost',vhost],cwd=ROOT,capture_output=True)
    if made_db:subprocess.run(['docker','compose','exec','-T','db','dropdb','-U','galala','--force',database],cwd=ROOT,capture_output=True)
