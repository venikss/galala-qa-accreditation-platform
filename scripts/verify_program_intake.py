"""Session/CSRF academic-intake and real program-export checks at isolated port 18080."""
from pathlib import Path
import hashlib,io,json,secrets,time,zipfile
import httpx
from docx import Document
from dotenv import dotenv_values
ROOT=Path(__file__).resolve().parents[1];BASE='http://127.0.0.1:18080';values=dotenv_values(ROOT/'.env');client=httpx.Client(base_url=BASE,timeout=45);checks=[]
def call(method,path,data=None,revision=None):
    headers={}
    if method!='GET':headers={'X-CSRFToken':client.get('/api/v1/auth/csrf/').json()['csrfToken'],'Origin':BASE}
    if revision is not None:headers['If-Match']=str(revision)
    result=client.request(method,'/api/v1'+path,json=data,headers=headers)
    if result.is_error:raise RuntimeError(f'{method} {path}: {result.status_code} {result.text[:600]}')
    return result.json() if result.status_code!=204 else None


def upload_accepted_source(workspace_id,payloads):
    """Use the real private upload/scanner path; never manufacture acceptance."""
    document=Document()
    document.add_heading('SYNTHETIC ACADEMIC SOURCE — VERIFICATION ONLY',level=1)
    document.add_paragraph('Training fixtures only. These are not official university facts or approved academic documents.')
    for label,payload in payloads:
        document.add_heading(label,level=2)
        document.add_paragraph(json.dumps(payload,ensure_ascii=False,indent=2))
    buffer=io.BytesIO();document.save(buffer);raw=buffer.getvalue()
    headers={'X-CSRFToken':client.get('/api/v1/auth/csrf/').json()['csrfToken'],'Origin':BASE}
    response=client.post('/api/v1/evidence/',headers=headers,data={'workspace':workspace_id,'title':'SYNTHETIC PROGRAM SOURCE ONLY','code':'SYN-INTAKE-SOURCE'},files={'file':('synthetic-academic-source.docx',raw,'application/vnd.openxmlformats-officedocument.wordprocessingml.document')})
    response.raise_for_status();asset=response.json();version_id=asset['versions'][0]['id']
    for _ in range(90):
        asset=call('GET',f'/evidence/{asset["id"]}/')
        version=next(row for row in asset['versions'] if row['id']==version_id)
        if version['scan_status']=='accepted':break
        if version['scan_status']=='rejected':raise RuntimeError('Synthetic academic source was rejected by the real scanner.')
        time.sleep(1)
    else:raise RuntimeError('Real academic source evidence scanner timed out.')
    assert version['sha256']==hashlib.sha256(raw).hexdigest()
    assert asset['approved_revision'] is None
    checks.append({'academic_source_uploaded':True,'real_source_scan':'accepted','source_hash_verified':True,'source_approval_not_inherited':True})
    return version_id,asset

def login(user,password):call('POST','/auth/login/',{'username':user,'password':password})
def review(row,action):return call('POST',f'/datasets/{row["id"]}/{action}/',{},row['revision'])
login(values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD']);tag=str(int(time.time()))
faculty=call('POST','/faculties/',{'name':'SYNTHETIC PROGRAM INTAKE ONLY','code':'INTAKE-'+tag});program=call('POST','/programs/',{'faculty':faculty['id'],'name':'SYNTHETIC PROGRAM ONLY','code':'SYN'})
password=secrets.token_urlsafe(24);users={}
for role in ('author','reviewer'):
    user=call('POST','/users/',{'username':f'intake-{role}-{tag}','password':password});call('POST','/memberships/',{'user':user['id'],'faculty':faculty['id'],'program':program['id'],'role':role});users[role]=user
login(users['author']['username'],password)
workspace=call('POST','/record-workspaces/resolve/',{'faculty':faculty['id'],'program':program['id'],'academic_year':'SYNTHETIC-2026','semester':'year'})
q={'source':'SYNTHETIC VERIFICATION ONLY','layout_source':'qualification-cs','qualification_name_ar':'مؤهل تجريبي للتحقق فقط','qualification_name_en':'SYNTHETIC QUALIFICATION ONLY','awarding_body':'SYNTHETIC FACULTY ONLY','academic_reference':'SYNTHETIC ACADEMIC STANDARD ONLY','plos':[{'code':'SYN-P1','text':'SYNTHETIC OUTCOME ONLY'}],'curriculum':[{'code':'SYN101','title':'SYNTHETIC COURSE ONLY','course_type':'Compulsory','credit_hours':3,'prerequisites':'','outcomes':['SYN-P1']}],'nqf_alignment':[{'outcome_code':'SYN-P1','knowledge':True}]}
spec={'source':'SYNTHETIC VERIFICATION ONLY','mission':'SYNTHETIC MISSION ONLY','degree':'SYNTHETIC DEGREE ONLY','duration_years':4,'credit_hours':3,'academic_reference':'SYNTHETIC STANDARD ONLY','plos':q['plos'],'curriculum':q['curriculum'],'components':[{'category':'Synthetic program requirements','courses':1,'credit_hours':3}]}
annual={'source':'SYNTHETIC VERIFICATION ONLY','analysis':'SYNTHETIC ANNUAL ANALYSIS ONLY','strengths':'SYNTHETIC STRENGTHS ONLY','weaknesses':'SYNTHETIC GAPS ONLY','follow_up':'SYNTHETIC FOLLOW-UP ONLY'}
source_version,source_evidence=upload_accepted_source(workspace['id'],[('Synthetic qualification',q),('Synthetic program specification',spec),('Synthetic annual report',annual)])
source_evidence=call('POST',f'/evidence/{source_evidence["id"]}/submit-record/',{},source_evidence['revision'])
for payload in (q,spec,annual):payload['evidence_versions']=[source_version]
rows=[{'kind':'qualification_description','code':'SYN-Q','title':'SYNTHETIC QUALIFICATION ONLY','period':'SYNTHETIC-2026','payload':q},{'kind':'program_specification','code':'SYN-SPEC','title':'SYNTHETIC SPECIFICATION ONLY','period':'SYNTHETIC-2026','payload':spec},{'kind':'program_report','code':'SYN-ANNUAL','title':'SYNTHETIC ANNUAL REPORT ONLY','period':'SYNTHETIC-2026','payload':annual}]
preview=call('POST',f'/record-workspaces/{workspace["id"]}/import-preview/',{'rows':rows});assert preview['valid']
assert not call('GET',f'/datasets/?workspace={workspace["id"]}')
receipt=call('POST',f'/record-workspaces/{workspace["id"]}/import-commit/',{'preview_id':preview['preview_id']});again=call('POST',f'/record-workspaces/{workspace["id"]}/import-commit/',{'preview_id':preview['preview_id']});assert receipt['record_ids']==again['record_ids']
records=[call('GET',f'/datasets/{id}/') for id in receipt['record_ids']];assert all(row['approved_revision'] is None for row in records)
assert all(row['payload']['evidence_versions']==[source_version] for row in records)
for i,row in enumerate(records):records[i]=review(row,'submit-record')
login(users['reviewer']['username'],password)
source_evidence=call('POST',f'/evidence/{source_evidence["id"]}/review-record/',{},source_evidence['revision'])
assert source_evidence['approved_revision']==source_evidence['revision']
for i,row in enumerate(records):records[i]=review(row,'review-record')
login(users['author']['username'],password)
framework=next(row for row in call('GET','/frameworks/') if row['type']=='program');study=call('POST','/studies/',{'title':'SYNTHETIC PROGRAM DOCUMENT TEST','faculty':faculty['id'],'program':program['id'],'academic_year':'SYNTHETIC-2026','cycle':'synthetic','framework':framework['id'],'profile':'full'})
selected=[]
for row in records:
    selected.append(call('POST',f'/studies/{study["id"]}/records/',{'resource':'datasets','record_id':row['id'],'revision':row['revision']},study['revision']));study=call('GET',f'/studies/{study["id"]}/')
    projected=call('GET',f'/datasets/{selected[-1]["target_id"]}/');assert projected['payload']['evidence_versions'] and projected['payload']['evidence_versions']!=[source_version]
    # Selection remaps the private evidence into this study rather than retaining a cross-scope ID.
    projected_source=projected['payload']['evidence_versions'][0]
    matches=[asset for asset in call('GET',f'/evidence/?study={study["id"]}') if any(version['id']==projected_source for version in asset['versions'])]
    assert len(matches)==1
    assert next(version for version in matches[0]['versions'] if version['id']==projected_source)['scan_status']=='accepted'
checks.append({'http_session_csrf':True,'preview_non_mutating':True,'atomic_import_drafts':3,'idempotent_commit':True,'independent_review_and_selection':True,'source_evidence_independently_reviewed':True,'source_references_remapped_into_study':True})
for kind,id in [('qualification-description',selected[0]['target_id']),('program-specification',selected[1]['target_id']),('program-report',selected[2]['target_id'])]:
    job=call('POST','/exports/',{'study_id':study['id'],'scope':'study','format':'pdf','kind':kind,'dataset_id':id})
    for _ in range(120):
        job=call('GET',f'/exports/{job["id"]}/')
        if job['status']=='succeeded':break
        if job['status']=='failed':raise RuntimeError(f'Program export failed: {job["error_code"]} {job["error_message"]}')
        time.sleep(1)
    else:raise RuntimeError('Real program document worker timed out')
    raw=client.get(job['download_url']).content;assert raw.startswith(b'%PDF') and hashlib.sha256(raw).hexdigest()==job['artifact_sha256'];assert job['dataset_id']==id
    checks.append({'real_queued_export':kind,'format':'pdf','selected_record_and_hash_verified':True})
    if kind=='program-report':
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(raw));assert len(reader.named_destinations)>=11
        text='\n'.join(page.extract_text() or '' for page in reader.pages)
        assert 'SYNTHETIC ANNUAL ANALYSIS ONLY' in text and 'Working report layout' in text
        checks.append({'annual_contents_bookmarks':11,'annual_working_layout_explicit':True})
    if kind=='qualification-description':
        saved=call('POST',f'/exports/{job["id"]}/evidence/',{});again=call('POST',f'/exports/{job["id"]}/evidence/',{});assert saved['id']==again['id']
        for _ in range(60):
            evidence=call('GET',f'/evidence/{saved["evidence_id"]}/')
            if evidence['versions'][0]['scan_status']=='accepted':break
            if evidence['versions'][0]['scan_status']=='rejected':raise RuntimeError('Generated qualification PDF rejected')
            time.sleep(1)
        else:raise RuntimeError('Generated evidence scan timed out')
        assert evidence['generated_source']['dataset_id']==id and evidence['approved_revision'] is None
        checks.append({'generated_evidence_idempotent':True,'real_pdf_scan':'accepted','record_provenance_preserved':True,'approval_not_inherited':True})
call('POST','/auth/logout/',{});assert client.get('/api/v1/record-workspaces/').status_code in (401,403)
output=ROOT/'var/verification/program-intake-workflow.json';output.write_text(json.dumps(checks,indent=2)+'\n');print(json.dumps(checks,indent=2))
