"""HTTP-only integration journey against the isolated local verification runtime.

No browser or real university data is used. This requires a running API and a
real document/scanning worker, not eager Celery or mocked scanner responses.
"""
from pathlib import Path
import hashlib
import io
import json
import time
import zipfile
import httpx
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
values=dotenv_values(ROOT/'.env')
client=httpx.Client(base_url='http://127.0.0.1:18080',timeout=30)
checks=[]

def call(method,path,data=None,**kwargs):
    if method!='GET':
        token=client.get('/api/v1/auth/csrf/').json()['csrfToken']
        kwargs['headers']={**kwargs.get('headers',{}),'X-CSRFToken':token,'Origin':'http://127.0.0.1:18080'}
    if data is not None:kwargs['data' if 'files' in kwargs else 'json']=data
    response=client.request(method,'/api/v1'+path,**kwargs)
    if response.is_error:raise RuntimeError(f'{method} {path}: {response.status_code}: {response.text[:600]}')
    return response.json() if response.status_code!=204 else None

for _ in range(30):
    try:
        if client.get('/api/v1/health/').status_code==200:break
    except httpx.TransportError:pass
    time.sleep(1)
else:raise RuntimeError('Verification API did not become ready')
assert client.get('/api/v1/studies/').status_code in (401,403)
call('POST','/auth/login/',{'username':values['GALALA_ADMIN_USERNAME'],'password':values['GALALA_ADMIN_PASSWORD']})
assert client.post('/api/v1/faculties/',json={'name':'must not be saved','code':'CSRF-BLOCK'}).status_code==403
checks.append({'session_login':True,'csrf_enforced':True,'unauthenticated_studies_denied':True})
fac=call('POST','/faculties/',{'name':'SYNTHETIC VERIFICATION ONLY','code':f'VERIFY-{int(time.time())}'})
program=call('POST','/programs/',{'name':'SYNTHETIC VERIFICATION PROGRAM','code':'VERIFY','faculty':fac['id']})
frameworks=call('GET','/frameworks/')
framework=next(x for x in frameworks if x['type']=='program')
study=call('POST','/studies/',{'title':'SYNTHETIC RUNTIME TEST ONLY','faculty':fac['id'],'program':program['id'],'academic_year':'TEST-2026','cycle':'runtime-verification','framework':framework['id'],'profile':'full'})
asset=call('POST','/evidence/',files={'file':('synthetic-proof.txt',b'SYNTHETIC EVIDENCE ONLY - no factual university claims','text/plain')},data={'study':study['id'],'title':'Synthetic runtime proof','code':'VERIFY-EV'})
version=asset['versions'][0]
for _ in range(45):
    asset=call('GET',f"/evidence/{asset['id']}/")
    version=asset['versions'][0]
    if version['scan_status']=='accepted':break
    if version['scan_status']=='rejected':raise RuntimeError('Clean fixture was rejected')
    time.sleep(1)
else:raise RuntimeError('Real evidence scanner did not process the upload')
indicator=framework['catalog']['standards'][0]['indicators'][0]
requirement=indicator['requirements'][0]
call('POST','/responses/',{'study':study['id'],'indicator_id':indicator['id'],'narrative':'Synthetic integration test only. Not an accreditation claim.','compliance':'partial'})
call('POST','/evidence-links/',{'study':study['id'],'indicator_id':indicator['id'],'requirement_id':requirement['id'],'evidence_version':version['id']})
checks.append({'real_worker_scan':version['scan_status'],'scanned_evidence_linked':True})

def export(data):
    job=call('POST','/exports/',{'study_id':study['id'],**data})
    for _ in range(100):
        job=call('GET',f"/exports/{job['id']}/")
        if job['status']=='succeeded':break
        if job['status']=='failed':raise RuntimeError(f"Export failed: {job['error_code']} {job['error_message']}")
        time.sleep(1)
    else:raise RuntimeError('Real document worker did not finish the job')
    artifact=client.get(job['download_url'])
    artifact.raise_for_status()
    assert hashlib.sha256(artifact.content).hexdigest()==job['artifact_sha256']
    checks.append({'queued_export':job['kind'],'status':job['status'],'artifact_checksum_verified':True,'bytes':len(artifact.content)})
    return artifact.content

raw=export({'kind':'evidence-package','scope':'indicator','selection_id':indicator['id'],'format':'zip'})
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    payload=json.loads(archive.read('study.json'))
    assert len(payload['responses'])==1
    assert len([p for p in archive.namelist() if p.startswith('evidence/')])==1
    assert all(item['indicator_id']==indicator['id'] for item in payload['evidence_links'])
course_payload=json.loads((ROOT/'var/verification/synthetic_course.json').read_text())
course=call('POST','/courses/',{'study':study['id'],'course_code':'VERIFY101','title':'SYNTHETIC TEST COURSE','payload':course_payload})
export({'kind':'course-spec','course_id':course['id'],'format':'pdf'})
export({'kind':'self-study','format':'pdf'})
backup=export({'kind':'study-backup','format':'zip'})
restored=call('POST','/exports/restore/',files={'file':('synthetic-backup.zip',backup,'application/zip')},data={'title':'SYNTHETIC RESTORE TEST ONLY','faculty':fac['id'],'program':program['id'],'academic_year':'TEST-2026','cycle':'restored-runtime'})
assert restored['status']=='draft'
restored_study=call('GET',f"/studies/{restored['study_id']}/")
assert restored_study['status']=='draft'
checks.append({'binary_backup_restore':True,'restored_draft':True})
assert client.get('/var/runtime-verification.env').status_code==404
assert client.get('/media/anything').status_code==404
html=client.get('/studies');assert html.status_code==200 and '<div id="app">' in html.text
checks.append({'spa_served':True,'private_paths_denied':True})
call('POST','/auth/logout/',{})
assert client.get('/api/v1/studies/').status_code in (401,403)
(ROOT/'var/verification/api-verification.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2))
