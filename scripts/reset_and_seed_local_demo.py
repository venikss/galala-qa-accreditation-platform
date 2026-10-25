"""Explicit local Docker reset and latest-file demonstration seed. Destructive by request."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import httpx

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-local-reset',action='store_true')
    args=parser.parse_args()
    if not args.confirm_local_reset:raise SystemExit('Explicit --confirm-local-reset is required. This removes existing local application data and backups.')
    def run(*command):subprocess.run(command,cwd=ROOT,check=True)
    run(sys.executable,'scripts/build_catalogs.py','--latest-only','--output','var/seed/latest-catalog.json')
    run('docker','compose','stop','--timeout','60','scheduler','worker','converter','proxy','api')
    # Stop every project producer/consumer before removing old queued jobs.
    queues=subprocess.check_output(['docker','compose','exec','-T','rabbitmq','rabbitmqctl','list_queues','--silent','--no-table-headers','name'],cwd=ROOT,text=True)
    for queue in queues.splitlines():
        if queue.strip() in ('celery','documents'):run('docker','compose','exec','-T','rabbitmq','rabbitmqctl','purge_queue',queue.strip())
    run('docker','compose','run','--rm','--no-deps','api','python','manage.py','reset_local_demo','--confirm-local-reset')
    # No native development server is active during this reset. Remove the old
    # fallback database and project-local recovery copies so old records cannot
    # reappear when someone later starts a native SQLite development process.
    removed=[]
    for path in [ROOT/'var/development.sqlite3',ROOT/'var/development.sqlite3-wal',ROOT/'var/development.sqlite3-shm',ROOT/'var/backups',ROOT/'var/private-media']:
        if path.exists():
            if path.is_dir() and not path.is_symlink():shutil.rmtree(path)
            else:path.unlink()
            removed.append(str(path.relative_to(ROOT)))
    report=ROOT/'var/seed/reset-summary.json';report.parent.mkdir(exist_ok=True,parents=True)
    report.write_text(json.dumps({'local_application_reset':True,'old_private_media_removed':True,'old_sessions_removed':True,'configured_administrator_preserved':True,'native_old_storage_removed':removed,'source_documents_modified':False},indent=2)+'\n')
    run('docker','compose','up','-d','api','worker','converter','scheduler','proxy')
    for _ in range(60):
        try:
            if httpx.get('http://127.0.0.1:8080/api/v1/health/',timeout=3).status_code==200:break
        except httpx.HTTPError:pass
        time.sleep(1)
    else:raise SystemExit('Local API did not become healthy after reset. No seed was attempted.')
    run(sys.executable,'scripts/seed_latest_demo.py')
    run(sys.executable,'scripts/prepare_faculty_demo.py')
    print('Local reset and fresh latest-file test seed completed.',flush=True)


if __name__=='__main__':main()
