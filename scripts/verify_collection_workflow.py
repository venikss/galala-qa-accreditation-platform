"""HTTP-only synthetic collection-plan verification on isolated localhost:18081.

Uses the dedicated galala_collection_http_check database. No browser or real
university records are used. This checks API behavior, not async worker delivery.
"""
from pathlib import Path
import argparse,json,secrets,time
import httpx
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--port',type=int,choices=(18080,18081),default=18081);args=parser.parse_args()
BASE=f'http://127.0.0.1:{args.port}'
values=dotenv_values(ROOT/'.env')
client=httpx.Client(base_url=BASE,timeout=30)
checks=[]

def call(method,path,data=None,revision=None):
    headers={}
    if method!='GET':headers={'X-CSRFToken':client.get('/api/v1/auth/csrf/').json()['csrfToken'],'Origin':BASE}
    if revision is not None:headers['If-Match']=str(revision)
    response=client.request(method,'/api/v1'+path,json=data,headers=headers)
    if response.is_error:raise RuntimeError(f'{method} {path}: {response.status_code} {response.text[:600]}')
    return response.json() if response.status_code!=204 else None

def login(name,password):call('POST','/auth/login/',{'username':name,'password':password})

for _ in range(30):
    try:
        if client.get('/api/v1/health/').status_code==200:break
    except httpx.TransportError:pass
    time.sleep(1)
else:raise RuntimeError('The isolated collection verification API did not become ready.')

login(values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD'])
faculty=call('POST','/faculties/',{'name':'SYNTHETIC COLLECTION TEST ONLY','code':f'COLL-{int(time.time())}'})
program=call('POST','/programs/',{'name':'SYNTHETIC PROGRAM','code':'SYN','faculty':faculty['id']})
password=secrets.token_urlsafe(24);users={}
for role in ('author','reviewer'):
    user=call('POST','/users/',{'username':f'collection-{role}-{int(time.time())}','password':password})
    call('POST','/memberships/',{'user':user['id'],'faculty':faculty['id'],'program':program['id'],'role':role});users[role]=user
login(users['author']['username'],password)
framework=next(f for f in call('GET','/frameworks/') if f['type']=='program')
study=call('POST','/studies/',{'title':'SYNTHETIC COLLECTION STUDY','faculty':faculty['id'],'program':program['id'],'academic_year':'TEST-2026','cycle':'synthetic','framework':framework['id']})
assert study['collection_plan_required']
assert not call('GET',f'/studies/{study["id"]}/readiness/')['collection']['ready']
workspace=call('POST','/record-workspaces/resolve/',{'faculty':faculty['id'],'program':program['id'],'academic_year':'TEST-2026','semester':'fall'})
payload=json.loads((ROOT/'sample-data/full-app-test.json').read_text())
payload['course_info'].update(course_name='SYNTHETIC TEST ONLY',course_code='SYN101',academic_year=workspace['academic_year'],semester=workspace['semester'].title())
course=call('POST','/courses/',{'workspace':workspace['id'],'title':'SYNTHETIC COURSE','course_code':'SYN101','payload':payload})
call('POST',f'/courses/{course["id"]}/submit-record/',{},course['revision'])
login(users['reviewer']['username'],password);course=call('POST',f'/courses/{course["id"]}/review-record/',{},course['revision'])
login(users['author']['username'],password)
selection=call('POST',f'/studies/{study["id"]}/records/',{'resource':'courses','record_id':course['id'],'revision':course['revision'],'course_stage':'specification'},study['revision'])
study=call('GET',f'/studies/{study["id"]}/')
rule={'key':'synthetic-inventory','title':'SYNTHETIC COURSE INVENTORY','resource':'courses','course_stage':'specification','codes':['SYN101'],'periods':[{'academic_year':workspace['academic_year'],'semester':workspace['semester']}],'minimum':1,'program':program['id']}
call('PUT',f'/studies/{study["id"]}/collection-plan/',{'rationale':'SYNTHETIC TEST ONLY. Not an official curriculum inventory.','rules':[rule]},study['revision'])
study=call('GET',f'/studies/{study["id"]}/')
assert not call('GET',f'/studies/{study["id"]}/readiness/')['collection']['ready']
login(users['reviewer']['username'],password)
confirmed=call('POST',f'/studies/{study["id"]}/collection-plan/confirm/',{'comment':'Verified the synthetic test inventory only.'},study['revision'])
assert confirmed['confirmed']
assert call('GET',f'/studies/{study["id"]}/readiness/')['collection']['ready']
checks.append({'new_study_requires_collection_plan':True,'reviewed_exact_period_inventory':True,'independent_confirmation':True,'explicit_specification_scope':True})
# Confirming a stronger requirement cannot turn a specification-only review into
# a complete-file approval. Restore the original requirement for the rest of the
# collection-plan snapshot and unselection checks.
login(users['author']['username'],password)
study=call('GET',f'/studies/{study["id"]}/')
call('PUT',f'/studies/{study["id"]}/collection-plan/',{'rationale':'Synthetic complete-file requirement must reject specification-only evidence.','rules':[{**rule,'course_stage':'complete_file'}]},study['revision'])
study=call('GET',f'/studies/{study["id"]}/')
login(users['reviewer']['username'],password)
call('POST',f'/studies/{study["id"]}/collection-plan/confirm/',{'comment':'Confirmed the synthetic complete-file requirement, not the source contents.'},study['revision'])
strict=call('GET',f'/studies/{study["id"]}/readiness/')['collection']
assert not strict['ready'] and strict['results'][0]['course_stage']=='complete_file'
assert strict['results'][0]['unreviewed_ids']==[selection['target_id']]
checks.append({'specification_review_does_not_satisfy_complete_file_requirement':True})
login(users['author']['username'],password)
study=call('GET',f'/studies/{study["id"]}/')
call('PUT',f'/studies/{study["id"]}/collection-plan/',{'rationale':'Restore the synthetic specification inventory for the remaining checks.','rules':[rule]},study['revision'])
study=call('GET',f'/studies/{study["id"]}/')
login(users['reviewer']['username'],password)
call('POST',f'/studies/{study["id"]}/collection-plan/confirm/',{'comment':'Confirmed the synthetic specification inventory.'},study['revision'])
assert call('GET',f'/studies/{study["id"]}/readiness/')['collection']['ready']
login(users['author']['username'],password)
snapshot=call('POST',f'/studies/{study["id"]}/snapshot/',{})
assert snapshot['payload']['collection_plan']['confirmed']
study=call('GET',f'/studies/{study["id"]}/')
call('PUT',f'/studies/{study["id"]}/collection-plan/',{'rationale':'SYNTHETIC expanded inventory','rules':[{**rule,'codes':['SYN101','SYN102']}]},study['revision'])
report=call('GET',f'/studies/{study["id"]}/readiness/')['collection']
assert not report['confirmed'] and report['results'][0]['missing_codes']==['SYN102']
checks.append({'plan_change_invalidates_confirmation':True,'missing_exact_code_reported':'SYN102','snapshot_preserves_original_plan':True})
study=call('GET',f'/studies/{study["id"]}/')
call('DELETE',f'/studies/{study["id"]}/records/{selection["id"]}/',revision=study['revision'])
assert not call('GET',f'/courses/?study={study["id"]}')
assert call('GET',f'/courses/{course["id"]}/')['id']==course['id']
study=call('GET',f'/studies/{study["id"]}/')
restored=call('POST',f'/studies/{study["id"]}/records/',{'resource':'courses','record_id':course['id'],'revision':course['revision'],'course_stage':'specification'},study['revision'])
assert restored['target_id']==selection['target_id']
checks.append({'safe_unselection':True,'original_record_preserved':True,'reselection_preserves_projection_id':True})
call('POST','/auth/logout/',{})
assert client.get('/api/v1/studies/').status_code in (401,403)
out=ROOT/'var/verification/collection-workflow.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
