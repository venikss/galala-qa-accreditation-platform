"""Exercise independent records through an isolated API and real async workers.

The dedicated verification runtime must listen on localhost:18080. Never point
this synthetic-data journey at an institutional or normal development database.
It writes its summary to var/verification/record-workflow.json; no browser opens.
"""
from pathlib import Path
import hashlib
import io
import json
import secrets
import time
import zipfile
import httpx
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:18080'
values=dotenv_values(ROOT/'.env')
client=httpx.Client(base_url=BASE,timeout=45)
checks=[]

def call(method,path,data=None,**kwargs):
    if method!='GET':
        csrf=client.get('/api/v1/auth/csrf/').json()['csrfToken']
        kwargs['headers']={**kwargs.get('headers',{}),'X-CSRFToken':csrf,'Origin':BASE}
    if data is not None:kwargs['data' if 'files' in kwargs else 'json']=data
    result=client.request(method,'/api/v1'+path,**kwargs)
    if result.is_error:raise RuntimeError(f'{method} {path}: {result.status_code}: {result.text[:600]}')
    return result.json() if result.status_code!=204 else None

def login(username,password):
    call('POST','/auth/login/',{'username':username,'password':password})

def transition(resource,row,action,comment=''):
    return call('POST',f'/{resource}/{row["id"]}/{action}/',{'comment':comment},headers={'If-Match':str(row['revision'])})

def export(workspace,course,kind,format):
    job=call('POST','/exports/',{'workspace_id':workspace['id'],'scope':'course','course_id':course['id'],'kind':kind,'format':format,'approved_only':True})
    for _ in range(100):
        job=call('GET',f'/exports/{job["id"]}/')
        if job['status']=='succeeded':break
        if job['status']=='cancelled':raise RuntimeError('Synthetic export was unexpectedly cancelled')
        if job['status']=='failed':raise RuntimeError(f'Export failed: {job["error_code"]} {job["error_message"]}')
        time.sleep(1)
    else:raise RuntimeError('Document worker did not complete export')
    response=client.get(job['download_url']);response.raise_for_status()
    assert hashlib.sha256(response.content).hexdigest()==job['artifact_sha256']
    checks.append({'independent_export':kind,'format':format,'checksum_verified':True})
    return response.content

login(values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD'])
faculty=call('POST','/faculties/',{'name':'SYNTHETIC RECORD WORKFLOW ONLY','code':f'RECORD-{int(time.time())}'})
program=call('POST','/programs/',{'name':'SYNTHETIC PROGRAM','code':'SYN','faculty':faculty['id']})
password=secrets.token_urlsafe(24)
users={}
for role in ('author','reviewer'):
    user=call('POST','/users/',{'username':f'record-{role}-{int(time.time())}','password':password})
    call('POST','/memberships/',{'faculty':faculty['id'],'program':program['id'],'user':user['id'],'role':role})
    users[role]=user
login(users['author']['username'],password)
assert not call('GET','/studies/')
workspace=call('POST','/record-workspaces/resolve/',{'faculty':faculty['id'],'program':program['id'],'academic_year':'TEST-2026','semester':'fall'})
again=call('POST','/record-workspaces/resolve/',{'faculty':faculty['id'],'program':program['id'],'academic_year':'TEST-2026','semester':'fall'})
assert again['id']==workspace['id']
asset=call('POST','/evidence/',{'workspace':workspace['id'],'title':'SYNTHETIC EVIDENCE','code':'SYN-EV'},files={'file':('synthetic.txt',b'SYNTHETIC TEST ONLY. NO UNIVERSITY CLAIMS.','text/plain')})
for _ in range(60):
    asset=call('GET',f'/evidence/{asset["id"]}/')
    if asset['versions'][0]['scan_status']=='accepted':break
    if asset['versions'][0]['scan_status']=='rejected':raise RuntimeError('Clean synthetic evidence was rejected')
    time.sleep(1)
else:raise RuntimeError('Real scanner did not process shared evidence')
asset=transition('evidence',asset,'submit-record')
login(users['reviewer']['username'],password);asset=transition('evidence',asset,'review-record')
login(users['author']['username'],password)
payload=json.loads((ROOT/'sample-data/full-app-test.json').read_text())
payload['course_info'].update(course_name='SYNTHETIC TEST COURSE ONLY',course_code='SYN101',academic_year='TEST-2026',semester='Fall')
payload['_supporting_evidence']={'curriculum_vitae':[{'evidence_id':asset['id'],'version_id':asset['versions'][0]['id'],'name':'synthetic.txt','mime':'text/plain'}]}
course=call('POST','/courses/',{'workspace':workspace['id'],'title':'SYNTHETIC OFFERING','course_code':'SYN101','payload':payload})
assert course['study'] is None and not call('GET','/studies/')
course=transition('courses',course,'submit-record')
login(users['reviewer']['username'],password)
course=transition('courses',course,'return-record','Clarify the synthetic course title.')
assert course['review_feedback']=='Clarify the synthetic course title.'
login(users['author']['username'],password)
course=call('PATCH',f'/courses/{course["id"]}/',{'title':'SYNTHETIC REVIEWED OFFERING'},headers={'If-Match':str(course['revision'])})
course=transition('courses',course,'submit-record')
login(users['reviewer']['username'],password);course=transition('courses',course,'review-record')
login(users['author']['username'],password)
checks.append({'records_without_study':True,'real_shared_evidence_scan':'accepted','returned_feedback':True,'independent_record_review':True})
framework=next(row for row in call('GET','/frameworks/') if row['type']=='program')
study=call('POST','/studies/',{'title':'SYNTHETIC PREPARATION ONLY','faculty':faculty['id'],'program':program['id'],'academic_year':'TEST-2026','cycle':'synthetic','framework':framework['id'],'profile':'full'})
selection=call('POST',f'/studies/{study["id"]}/records/',{'resource':'courses','record_id':course['id'],'revision':course['revision']},headers={'If-Match':str(study['revision'])})
pinned=call('GET',f'/courses/{selection["target_id"]}/')
assert pinned['source_record']['id']==course['id']
reference=pinned['payload']['_supporting_evidence']['curriculum_vitae'][0]
assert reference['version_id']!=asset['versions'][0]['id']
assert client.get(f'/api/v1/evidence/{reference["evidence_id"]}/download/?version={reference["version_id"]}').content==b'SYNTHETIC TEST ONLY. NO UNIVERSITY CLAIMS.'
course=call('PATCH',f'/courses/{course["id"]}/',{'title':'SYNTHETIC NEW VERSION'},headers={'If-Match':str(course['revision'])})
assert call('GET',f'/courses/{pinned["id"]}/')['title']==pinned['title']
assert course['reviewed_source']['revision']==pinned['revision']
course=transition('courses',course,'submit-record')
login(users['reviewer']['username'],password);course=transition('courses',course,'review-record')
login(users['author']['username'],password)
study=call('GET',f'/studies/{study["id"]}/')
call('POST',f'/studies/{study["id"]}/records/',{'resource':'courses','record_id':course['id'],'revision':course['revision'],'replace':True},headers={'If-Match':str(study['revision'])})
assert call('GET',f'/courses/{pinned["id"]}/')['title']==course['title']
checks.append({'reviewed_dependencies_remapped':True,'private_file_bytes_preserved':True,'source_edit_did_not_update_selection':True,'explicit_reviewed_update':True})
# Upgrade the synthetic offering through the explicit academic lifecycle. The
# legacy selection checks above deliberately remain specification-only.
login(values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD'])
plo_rows={row['po_code']:row['po_text'] for row in course['payload']['clos'] if row.get('po_code') and row.get('po_text')}
source_evidence=[asset['versions'][0]['id']]
source_bodies={
    'course_catalog':{'edition':'SYNTHETIC-2026','courses':[{'code':course['course_code'],'title':course['title']} ]},
    'program_specification':{'mission':'SYNTHETIC TRAINING MISSION ONLY','degree':'SYNTHETIC DEGREE ONLY','duration_years':4,'credit_hours':120,'academic_reference':'SYNTHETIC REFERENCE ONLY','plos':[{'code':code,'text':text} for code,text in plo_rows.items()]},
    'course_policy':{'edition':'SYNTHETIC-2026','profile':'flexible','reference':'SYNTHETIC ASSESSMENT POLICY ONLY','week_count':len(course['payload']['schedule']),'cognitive_levels':['Apply'],'required_evidence':[],'assessment_groups':[]},
}
source_candidates={}
for kind,body in source_bodies.items():
    candidate=call('POST','/datasets/',{'workspace':workspace['id'],'kind':kind,'code':'SYN-'+kind,'title':'SYNTHETIC '+kind,'period':workspace['academic_year'],'payload':{'source':'Synthetic verification source; not an institutional academic claim.','evidence_versions':source_evidence,**body}})
    source_candidates[kind]=transition('datasets',candidate,'submit-record')
login(users['reviewer']['username'],password)
for kind,candidate in source_candidates.items():
    source_candidates[kind]=transition('datasets',candidate,'review-record')
login(users['author']['username'],password)
source_options=call('GET',f'/record-workspaces/{workspace["id"]}/course-sources/')
pins={}
for kind,bucket,field in [('course_catalog','catalogs','catalog_revision'),('program_specification','programs','program_revision'),('course_policy','policies','policy_revision')]:
    chosen=next(row for row in source_options[bucket] if row['record_id']==source_candidates[kind]['id'] and row['revision']==source_candidates[kind]['revision'])
    pins[field]=chosen['id']
updated=course['payload'];updated['version']='2';updated['sources']=pins
updated['policy']=next(row['payload'] for row in source_options['policies'] if row['id']==pins['policy_revision'])
for activity in updated['assessments']:
    activity['max_marks']=activity.get('max_marks') or activity.get('marks') or activity.get('percentage') or '0'
    if activity.get('category')=='other':activity['other_description']='Synthetic additional assessed coursework only.'
course=call('PATCH',f'/courses/{course["id"]}/',{'payload':updated},headers={'If-Match':str(course['revision'])})
workflow=call('POST',f'/courses/{course["id"]}/stage-submit/',{'stage':'specification'},headers={'If-Match':str(course['revision'])})
assert workflow['stages']['specification']['state']=='submitted'
login(users['reviewer']['username'],password)
workflow=call('POST',f'/courses/{course["id"]}/stage-review/',{'stage':'specification','approved':False,'comment':'Verify the synthetic official-source associations before approval.'},headers={'If-Match':str(course['revision'])})
assert workflow['stages']['specification']['state']=='returned'
login(users['author']['username'],password)
call('POST',f'/courses/{course["id"]}/stage-submit/',{'stage':'specification'},headers={'If-Match':str(course['revision'])})
login(users['reviewer']['username'],password)
workflow=call('POST',f'/courses/{course["id"]}/stage-review/',{'stage':'specification','approved':True,'comment':'Synthetic planning snapshot independently checked.'},headers={'If-Match':str(course['revision'])})
assert workflow['stages']['specification']['state']=='approved'
login(users['author']['username'],password)
required_categories=set(course['payload']['policy'].get('required_examination_categories',['midterm','final_written','final_practical','final_oral','practical','oral']))
first_topic=next(row for row in course['payload']['schedule'] if row.get('topic','').strip())
first_clo=next(row for row in course['payload']['clos'] if row.get('clo_text','').strip())
exam_count=0
for activity in list(course['payload']['assessments']):
    if activity.get('archived') or float(activity.get('percentage') or 0)<=0 or (activity.get('category') not in required_categories and activity['key'] not in required_categories):continue
    entry={'id':'synthetic-'+activity['key'],'assessment_key':activity['key'],'title':'SYNTHETIC '+activity['label'],'date':'2026-11-01','duration_minutes':'60','policy_reference':course['payload']['policy']['reference'],'questions':[{'id':'question-1','identifier':'Q1','topic_id':first_topic['id'],'clo_ids':[first_clo['id']],'marks':activity['max_marks'],'format':'Problem solving','cognitive_level':'Apply'}],'evidence':[]}
    course=call('POST',f'/courses/{course["id"]}/examinations/',{'examination':entry},headers={'If-Match':str(course['revision'])})
    examination=next(row for row in call('GET',f'/courses/{course["id"]}/examinations/')['results'] if row['external_id']==entry['id'])
    call('POST',f'/courses/{course["id"]}/examination-review/',{'examination_id':examination['id'],'operation':'submit'},headers={'If-Match':str(course['revision'])})
    login(users['reviewer']['username'],password)
    approved=call('POST',f'/courses/{course["id"]}/examination-review/',{'examination_id':examination['id'],'operation':'approve','comment':'Synthetic examination alignment independently verified.'},headers={'If-Match':str(course['revision'])})
    assert approved['approved_revision']==approved['revision'];exam_count+=1
    login(users['author']['username'],password)
workflow=call('POST',f'/courses/{course["id"]}/stage-submit/',{'stage':'complete_file'},headers={'If-Match':str(course['revision'])})
assert workflow['stages']['complete_file']['state']=='submitted'
login(users['reviewer']['username'],password)
workflow=call('POST',f'/courses/{course["id"]}/stage-review/',{'stage':'complete_file','approved':True,'comment':'Synthetic completed file independently verified.'},headers={'If-Match':str(course['revision'])})
assert workflow['stages']['complete_file']['state']=='approved'
login(users['author']['username'],password)
course=call('GET',f'/courses/{course["id"]}/')
study=call('GET',f'/studies/{study["id"]}/')
call('POST',f'/studies/{study["id"]}/records/',{'resource':'courses','record_id':course['id'],'revision':course['revision'],'replace':True,'course_stage':'complete_file'},headers={'If-Match':str(study['revision'])})
assert call('GET',f'/courses/{pinned["id"]}/')['payload']['_workflow_provenance']['stage']=='complete_file'
checks.append({'reviewed_catalog_program_policy_pins':True,'explicit_specification_return_and_approval':True,'independently_reviewed_examinations':exam_count,'complete_file_approved':True,'complete_file_study_selection':True})
assert export(workspace,course,'course-spec','pdf').startswith(b'%PDF')
raw=export(workspace,course,'course-package','zip')
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    assert len({name.split('/')[0] for name in archive.namelist() if '/' in name})>=13
    assert any(name.endswith('synthetic.txt') for name in archive.namelist())
checks.append({'course_package_folders':13,'reviewed_attachment_included':True})
# Real accepted DOCX → Celery parser → proposal, with no automatic record commit.
raw_specification=export(workspace,course,'course-spec','docx')
source_doc=call('POST','/evidence/',{'workspace':workspace['id'],'title':'SYNTHETIC GENERATED SPECIFICATION INTAKE','code':'SYN-SPEC-INTAKE'},files={'file':('synthetic-course-specification.docx',raw_specification,'application/vnd.openxmlformats-officedocument.wordprocessingml.document')})
for _ in range(60):
    source_doc=call('GET',f'/evidence/{source_doc["id"]}/')
    status=source_doc['versions'][0]['scan_status']
    if status=='accepted':break
    if status=='rejected':raise RuntimeError('Synthetic DOCX source was rejected by the scanner')
    time.sleep(1)
else:raise RuntimeError('Real scanner did not accept the synthetic source document')
preview=call('POST',f'/record-workspaces/{workspace["id"]}/document-preview/',{'evidence_version':source_doc['versions'][0]['id'],'kind':'course_specification'})
for _ in range(60):
    preview=call('GET',f'/record-workspaces/{workspace["id"]}/document-preview/?preview_id={preview["id"]}')
    if preview['status']=='ready':break
    if preview['status'] in ('needs_manual','expired'):raise RuntimeError('Synthetic source extraction needs manual processing: '+str(preview['warnings']))
    time.sleep(1)
else:raise RuntimeError('The real document-intake worker did not complete the preview')
assert preview['source_hash']==hashlib.sha256(raw_specification).hexdigest()
extracted=next(row for row in preview['proposals']['clos'] if row['code']==first_clo['clo_code'])
assert extracted['text']==first_clo['clo_text']
assert preview['proposals']['manual_verification_required'] and not preview['committed_records']
checks.append({'real_docx_scan':'accepted','real_celery_extraction':'ready','source_hash_verified':True,'clo_wording_and_location_verified':bool(extracted['location']),'extraction_did_not_commit_or_approve':True})

call('POST','/auth/logout/',{})
assert client.get('/api/v1/record-workspaces/').status_code in (401,403)
output=ROOT/'var/verification/record-workflow.json';output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
