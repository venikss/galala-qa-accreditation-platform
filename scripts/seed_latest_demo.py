"""Populate an EMPTY local development API using LATEST FILES and explicit test scenarios.

Does not reset data itself. Run reset_local_demo separately with its explicit flag.
Never marks a source document academically verified or sends anything externally.
"""
import argparse
import copy
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import secrets
import sys
import time
from urllib.parse import urlparse
import httpx
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.latest_demo_data import source_extract, course_payload, test_plos, TEST_NOTICE


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',default='http://127.0.0.1:8080')
    parser.add_argument('--catalog',type=Path,default=ROOT/'var/seed/latest-catalog.json')
    args=parser.parse_args();base=args.base_url.rstrip('/')
    parsed=urlparse(base)
    if parsed.hostname not in ('localhost','127.0.0.1') or parsed.scheme!='http':raise SystemExit('Local development HTTP only.')
    catalog=json.loads(args.catalog.read_text())
    if catalog.get('supplementalSources') or any(not path.startswith('LATEST FILES/') for path in catalog['sources']):raise SystemExit('Use build_catalogs.py --latest-only first.')
    output=ROOT/'var/seed';output.mkdir(parents=True,exist_ok=True)
    values=dotenv_values(ROOT/'.env')
    clients={};report={'schema':'latest-files-test-seed/v1','notice':TEST_NOTICE,'source_files':[],'ambiguous_catalog_rows':[],'programs':[],'exports':[]}

    def call(who,method,path,body=None,revision=None,files=None):
        client=clients[who];headers={'Origin':base}
        if revision is not None:headers['If-Match']=str(revision)
        response=client.request(method,'/api/v1'+path,headers=headers,**({'data':body,'files':files} if files else {'json':body}))
        if response.is_error:raise RuntimeError(f'{who} {method} {path}: {response.status_code}: {response.text[:1800]}')
        return response.json() if response.status_code!=204 else None

    def login(who,username,password):
        client=httpx.Client(base_url=base,timeout=120);clients[who]=client
        client.headers['X-CSRFToken']=client.get('/api/v1/auth/csrf/').json()['csrfToken']
        call(who,'POST','/auth/login/',{'username':username,'password':password})
        client.headers['X-CSRFToken']=client.get('/api/v1/auth/csrf/').json()['csrfToken']

    def review(resource,row,creator='qa'):
        call(creator,'POST',f'/{resource}/{row["id"]}/submit-record/',{},row['revision'])
        return call('reviewer','POST',f'/{resource}/{row["id"]}/review-record/',{'comment':'TEST ONLY: independent simulated review for local workflow testing; not academic approval.'},row['revision'])

    def evidence(workspace,title,code,filename,raw,mime='text/plain'):
        row=call('qa','POST','/evidence/',{'workspace':workspace['id'],'title':title,'code':code},files={'file':(filename,raw,mime)})
        for _ in range(90):
            row=call('qa','GET',f'/evidence/{row["id"]}/');version=row['versions'][0]
            if version['scan_status']=='accepted':break
            if version['scan_status']=='rejected':raise RuntimeError(f'Seed source rejected: {filename}')
            time.sleep(1)
        else:raise RuntimeError(f'Real scanner timeout: {filename}')
        if version['sha256']!=hashlib.sha256(raw).hexdigest():raise RuntimeError('Seed source checksum mismatch')
        row=review('evidence',row)
        return row,version

    def dataset(workspace,kind,code,title,payload,reviewed=True):
        row=call('qa','POST','/datasets/',{'workspace':workspace['id'],'kind':kind,'code':code,'title':title,'period':workspace['academic_year'],'payload':payload})
        return review('datasets',row) if reviewed else row

    def workspace(faculty,program=None,year='2026/2027',semester='year'):
        return call('admin','POST','/record-workspaces/resolve/',{'faculty':faculty['id'],'program':program['id'] if program else None,'academic_year':year,'semester':semester})

    def approve_stage(course,stage,returned=False):
        call('author','POST',f'/courses/{course["id"]}/stage-submit/',{'stage':stage},course['revision'])
        return call('reviewer','POST',f'/courses/{course["id"]}/stage-review/',{'stage':stage,'approved':not returned,'comment':'TEST ONLY: '+('Clarify the teaching plan and source references, then resubmit.' if returned else 'Simulated independent academic review for testing.')},course['revision'])

    def make_exams(course):
        for activity in course['payload']['assessments']:
            if activity['key'] not in ('midterm','final_written'):continue
            maximum=float(activity['max_marks']);clos=[c for c in course['payload']['clos'] if c.get('clo_text')]
            year=int(course['payload']['course_info']['academic_year'][:4])
            entry={'id':'test-'+activity['key'],'assessment_key':activity['key'],'title':'TEST ONLY — '+activity['label'],'date':f'{year}-11-15' if activity['key']=='midterm' else f'{year+1}-01-15','duration_minutes':'60','policy_reference':course['payload']['policy']['reference'],'confidential':True,'questions':[{'id':f'q-{i+1}','identifier':f'Q{i+1}','topic_id':course['payload']['schedule'][i]['id'],'clo_ids':[clo['id']],'marks':str(maximum/len(clos)),'format':'Problem solving','cognitive_level':'Apply'} for i,clo in enumerate(clos)],'evidence':[]}
            course=call('author','POST',f'/courses/{course["id"]}/examinations/',{'examination':entry},course['revision'])
            exam=next(e for e in call('author','GET',f'/courses/{course["id"]}/examinations/')['results'] if e['external_id']==entry['id'])
            call('author','POST',f'/courses/{course["id"]}/examination-review/',{'examination_id':exam['id'],'operation':'submit'},course['revision'])
            call('reviewer','POST',f'/courses/{course["id"]}/examination-review/',{'examination_id':exam['id'],'operation':'approve','comment':'TEST ONLY: simulated blueprint review.'},course['revision'])
        return course

    login('admin',values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD'])
    if any(call('admin','GET',path) for path in ['/faculties/','/courses/','/studies/']):raise SystemExit('Seed requires an empty local application. Existing data was not modified.')
    call('admin','PATCH','/notification-preferences/',{'email_enabled':False})
    faculty=call('admin','POST','/faculties/',{'name':catalog['programs'][0]['faculty'],'code':'CSE'})
    accounts={};lines=['LOCAL TEST ACCOUNTS ONLY','Application: '+base,'Existing configured administrator login is unchanged.','']
    for role,membership in [('qa','faculty_admin'),('author','author'),('reviewer','reviewer'),('viewer','viewer')]:
        password=secrets.token_urlsafe(24);username='test.'+role
        user=call('admin','POST','/users/',{'username':username,'password':password,'first_name':'TEST','last_name':role.title(),'email':username+'@example.invalid'})
        call('admin','POST','/memberships/',{'faculty':faculty['id'],'program':None,'user':user['id'],'role':membership})
        login(role,username,password);call(role,'PATCH','/notification-preferences/',{'email_enabled':False})
        accounts[role]=user;lines.extend([f'{role.title()}: {username}',f'Password: {password}',''])
    credentials=output/'demo-credentials.txt';credentials.touch(mode=0o600);credentials.chmod(0o600);credentials.write_text('\n'.join(lines))
    faculty_workspace=workspace(faculty)
    for path in sorted((ROOT/'LATEST FILES').glob('*.docx')):
        if 'qualification' in path.name.lower():continue
        raw,digest=source_extract(path)
        asset,version=evidence(faculty_workspace,'Source extract — '+path.stem,'LATEST-'+digest[:12],path.stem+'.source-extract.txt',raw)
        report['source_files'].append({'original':str(path.relative_to(ROOT)),'original_sha256':digest,'evidence_id':asset['id'],'extract_version':version['id'],'kind':'passive text extract'})
    frameworks=call('admin','GET','/frameworks/');program_framework=next(f for f in frameworks if f['type']=='program');institutional_framework=next(f for f in frameworks if f['type']=='institutional')
    all_courses=[];primary=[]
    for config in catalog['programs']:
        program=call('admin','POST','/programs/',{'faculty':faculty['id'],'code':config['id'].upper(),'name':config['name']})
        scope=workspace(faculty,program);source_path=ROOT/'LATEST FILES'/config['source']
        raw,digest=source_extract(source_path)
        asset,source_version=evidence(scope,'Source extract — '+config['name'],'LATEST-'+config['id'].upper(),source_path.stem+'.source-extract.txt',raw)
        report['source_files'].append({'original':str(source_path.relative_to(ROOT)),'original_sha256':digest,'evidence_id':asset['id'],'extract_version':source_version['id'],'kind':'passive text extract'})
        source_ref={'source':f'Extracted from LATEST FILES/{config["source"]}; original SHA256 {digest}. Test review only; academic applicability is unconfirmed.','evidence_versions':[source_version['id']]}
        candidates=[c for c in catalog['courses'] if c['program_id']==config['id']];grouped=defaultdict(list)
        for candidate in candidates:grouped[candidate['course_code']].append(candidate)
        entries=[]
        for code,rows in grouped.items():
            if len({r['course_name'] for r in rows})>1:
                report['ambiguous_catalog_rows'].append({'program':config['id'],'code':code,'titles':[r['course_name'] for r in rows],'action':'Excluded from selectable catalog; original rows retained in source extract and latest-catalog.json.'});continue
            entries.append(rows[0])
        dataset(scope,'course_catalog','LATEST-CATALOG','TEST REVIEW — Latest curriculum catalog — '+config['id'].upper(),{**source_ref,'edition':'LATEST FILES — local test import','courses':[{'code':e['course_code'],'title':e['course_name'],'department':e['department'],'level':e['academic_level'],'course_type':e['course_type'],'prerequisites':e.get('prerequisites') or ''} for e in entries]})
        known={c['label'] for g in config['standards'] for c in g['codes']}
        qualification_curriculum=[]
        for e in entries:
            try:credits=float(e.get('credit_hours') or 0)
            except ValueError:credits=0
            if credits>0:qualification_curriculum.append({'code':e['course_code'],'title':e['course_name'],'course_type':e['course_type'] or 'Source not specified','credit_hours':credits,'prerequisites':e.get('prerequisites') or '','outcomes':[code for code in e.get('qualification_outcomes',[]) if code in known]})
        dataset(scope,'qualification_description','LATEST-QUALIFICATION','SOURCE CANDIDATE — Qualification reference standards — '+config['id'].upper(),{**source_ref,'layout_source':'qualification-'+config['id'],'qualification_name_ar':'وصف مؤهل مستورد للاختبار ويحتاج إلى مراجعة','qualification_name_en':config['name'],'awarding_body':'Galala University','academic_reference':'NARS reference standards transcribed from the supplied qualification description; not substituted for program-specific PLOs.','plos':[{'code':c['label'],'text':c['description']} for g in config['standards'] for c in g['codes']],'curriculum':qualification_curriculum,'nqf_required':False,'nqf_exemption_reason':'TEST IMPORT CANDIDATE: NQF applicability and matrix require academic confirmation; this is not an approved exemption.'},reviewed=False)
        synthetic={'source':TEST_NOTICE+' Generated solely for local workflow testing; not extracted as official PLOs or policy.','evidence_versions':[]}
        specimen=json.dumps({'notice':TEST_NOTICE,'program':config['name'],'plos':test_plos(config['name']),'results':{'started':60,'completed':58,'passed':52,'absent':2}},indent=2).encode()
        test_asset,test_version=evidence(scope,'TEST ONLY — Simulated outcomes, policy and results','TEST-RESULTS',config['id']+'-simulated-data.txt',specimen)
        synthetic['evidence_versions']=[test_version['id']]
        dataset(scope,'program_specification','TEST-PROGRAM','TEST ONLY — Simulated program PLOs — '+config['id'].upper(),{**synthetic,'mission':'TEST ONLY: demonstrate independent quality assurance workflows.','degree':'TEST degree description','duration_years':4,'credit_hours':120,'academic_reference':'TEST ONLY: distinct from NARS reference standards in the source qualification.','plos':test_plos(config['name'])})
        dataset(scope,'course_policy','TEST-POLICY','TEST ONLY — Assessment and evidence policy — '+config['id'].upper(),{**synthetic,'edition':'TEST-2026','profile':'flexible','reference':'TEST ONLY — simulated assessment policy','week_count':15,'credit_maximum':100,'fractional_credits':True,'max_weekly_hours':168,'cognitive_levels':['Apply'],'required_evidence':['coursework_results'],'assessment_groups':[{'category':'project','percentage':20},{'category':'midterm','percentage':30},{'category':'final_written','percentage':50}]})
        options=call('admin','GET',f'/record-workspaces/{scope["id"]}/course-sources/')
        pins={field:options[bucket][0]['id'] for field,bucket in [('catalog_revision','catalogs'),('program_revision','programs'),('policy_revision','policies')]}
        pins.update(catalog_title=options['catalogs'][0]['title'],program_title=options['programs'][0]['title']);policy=options['policies'][0]['payload']
        eligible=[e for e in entries if e.get('academic_level') and e.get('course_type')]
        if len(eligible)<4:raise RuntimeError('Four source-defined courses with known levels/types are required for '+config['id'])
        preferred=next((e for e in eligible if e['course_code']=='MAT114'),eligible[0]);selected=[preferred]+[e for e in eligible if e is not preferred][:3]
        scenario_rows=[]
        for index,entry in enumerate(selected):
            semester=(entry.get('semester') or 'Fall').lower();offering=workspace(faculty,program,semester=semester)
            payload=course_payload(entry,config,pins,policy,detailed=True,completed=index==0,semester=semester.title())
            if index==0:
                offering_results=json.dumps({'notice':TEST_NOTICE,'course_code':entry['course_code'],'academic_year':offering['academic_year'],'semester':semester,'results':payload['course_report']},indent=2).encode()
                course_asset,course_version=evidence(offering,'TEST ONLY — '+entry['course_code']+' simulated coursework results','TEST-COURSE-RESULTS',entry['course_code']+'-test-results.txt',offering_results)
                payload['_supporting_evidence']={'coursework_results':[{'evidence_id':course_asset['id'],'version_id':course_version['id'],'name':course_version['original_name'],'mime':'text/plain'}]}
            course=call('admin','POST','/courses/',{'workspace':offering['id'],'course_code':entry['course_code'],'title':entry['course_name'],'assigned_to':accounts['author']['id'],'payload':payload})
            call('admin','POST',f'/courses/{course["id"]}/assignment/',{'assigned_to':accounts['author']['id'],'reviewer':accounts['reviewer']['id'],'due_at':(datetime.now(timezone.utc)+timedelta(days=-2 if index==3 else 7)).isoformat(),'assignment_revision':1},course['revision'])
            if index==0:
                action=call('author','POST','/actions/',{'workspace':offering['id'],'title':'TEST ONLY — Guided practice follow-up','description':TEST_NOTICE,'owner':accounts['author']['id'],'assigned_to':accounts['author']['id'],'deadline':'2026-11-15','target':'TEST practice completion target','status':'in_progress'})
                review('actions',action,'author')
                payload=course['payload'];payload['course_report']['improvement_action_ids']=[action['id']]
                payload['course_report']['results_source']={'filename':course_version['original_name'],'sha256':course_version['sha256'],'imported_at':datetime.now(timezone.utc).isoformat(),'course_code':course['course_code'],'academic_year':offering['academic_year'],'semester':semester.title(),'method':'Explicit synthetic local fixture; no real student results imported.'}
                course=call('author','PATCH',f'/courses/{course["id"]}/',{'payload':payload},course['revision'])
                approve_stage(course,'specification');course=make_exams(course);approve_stage(course,'complete_file')
                course=call('admin','GET',f'/courses/{course["id"]}/');primary.append((course,offering,program))
                state='complete_file_approved'
            elif index==1:approve_stage(course,'specification');state='specification_approved'
            elif index==2:call('author','POST',f'/courses/{course["id"]}/stage-submit/',{'stage':'specification'},course['revision']);state='awaiting_specification_review'
            else:approve_stage(course,'specification',returned=True);state='returned_for_changes'
            all_courses.append(course);scenario_rows.append({'id':course['id'],'code':course['course_code'],'state':state,'url':f'{base}/records/courses?workspace={offering["id"]}&course_id={course["id"]}'})
        study=call('admin','POST','/studies/',{'title':'TEST ONLY — '+config['id'].upper()+' self-study','faculty':faculty['id'],'program':program['id'],'academic_year':'2026/2027','cycle':'LOCAL TEST ONLY','framework':program_framework['id'],'profile':'full'})
        complete=call('admin','GET',f'/courses/{scenario_rows[0]["id"]}/')
        call('admin','POST',f'/studies/{study["id"]}/records/',{'resource':'courses','record_id':complete['id'],'revision':complete['revision'],'course_stage':'complete_file'},study['revision'])
        study=call('admin','GET',f'/studies/{study["id"]}/')
        rule={'key':'test-complete-course','title':'TEST ONLY — One complete course file','resource':'courses','codes':[complete['course_code']],'periods':[{'academic_year':'2026/2027','semester':primary[-1][1]['semester']}],'minimum':1,'program':program['id'],'course_stage':'complete_file'}
        call('admin','PUT',f'/studies/{study["id"]}/collection-plan/',{'rationale':'TEST ONLY: minimal collection plan for demonstrating complete-file selection; not a curriculum completeness claim.','rules':[rule]},study['revision'])
        study=call('admin','GET',f'/studies/{study["id"]}/');call('reviewer','POST',f'/studies/{study["id"]}/collection-plan/confirm/',{'comment':'TEST ONLY: simulated inventory confirmation.'},study['revision'])
        dataset(scope,'students','TEST-STUDENTS','TEST ONLY — Simulated student statistics',{**synthetic,'cohort':'TEST cohort','admitted':60,'enrolled':60,'progressed':52,'completed':58,'withdrew':0,'surveyed_graduates':0,'employed':0,'boundary_definition':'TEST ONLY: enrolled60, exam participants58, passed52, absent2; fabricated solely for testing.'})
        report['programs'].append({'code':config['id'].upper(),'id':program['id'],'catalog_entries':len(entries),'source_candidates_require_academic_review':True,'course_scenarios':scenario_rows,'study_url':base+'/studies/'+study['id']})
        (output/'seed-progress.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        print(f'Seeded {config["id"].upper()}: {len(entries)} curriculum entries; four course scenarios and self-study.',flush=True)
    report['historical_test_offerings']=[]
    original,_,program=primary[0]
    for year in [2023,2024,2025]:
        period=f'{year}/{year+1}';scope=workspace(faculty,program,year=period,semester='fall')
        payload=copy.deepcopy(original['payload']);payload['examinations']=[]
        payload['course_info'].update(academic_year=period,semester='Fall')
        payload['course_report']['improvement_action_ids']=[];payload['course_report'].pop('results_source',None)
        raw=json.dumps({'notice':TEST_NOTICE,'academic_year':period,'course_code':original['course_code'],'results':payload['course_report']},indent=2).encode()
        asset,version=evidence(scope,'TEST ONLY — Historical simulated coursework results','TEST-HISTORICAL-RESULTS',original['course_code']+'-'+str(year)+'-test-results.txt',raw)
        payload['_supporting_evidence']={'coursework_results':[{'evidence_id':asset['id'],'version_id':version['id'],'name':version['original_name'],'mime':'text/plain'}]}
        course=call('admin','POST','/courses/',{'workspace':scope['id'],'course_code':original['course_code'],'title':original['title'],'assigned_to':accounts['author']['id'],'payload':payload})
        approve_stage(course,'specification');course=make_exams(course);approve_stage(course,'complete_file')
        all_courses.append(course);report['historical_test_offerings'].append({'id':course['id'],'course_code':course['course_code'],'academic_year':period,'state':'complete_file_approved'})
    print('Seeded three previous academic-year examination histories.',flush=True)
    call('admin','POST','/studies/',{'title':'TEST ONLY — Faculty self-study','faculty':faculty['id'],'program':None,'academic_year':'2026/2027','cycle':'LOCAL TEST ONLY','framework':institutional_framework['id'],'profile':'full'})
    # Generate actual downloadable results for the first complete offering.
    course,offering,_=primary[0]
    for kind,fmt in [('course-spec','pdf'),('course-package','zip')]:
        job=call('admin','POST','/exports/',{'workspace_id':offering['id'],'scope':'course','course_id':course['id'],'kind':kind,'format':fmt,'approved_only':True})
        for _ in range(150):
            job=call('admin','GET',f'/exports/{job["id"]}/')
            if job['status']=='succeeded':break
            if job['status'] in ('failed','cancelled'):raise RuntimeError('Seed export failed: '+str(job.get('error_message')))
            time.sleep(1)
        else:raise RuntimeError('Seed export timeout')
        response=clients['admin'].get(job['download_url']);response.raise_for_status()
        assert hashlib.sha256(response.content).hexdigest()==job['artifact_sha256']
        (output/(course['course_code']+'-test.'+fmt)).write_bytes(response.content)
        report['exports'].append({'id':job['id'],'kind':kind,'format':fmt,'sha256':job['artifact_sha256'],'download_url':job['download_url']})
    report.update(imported_curriculum_rows=len(catalog['courses']),selectable_catalog_entries=sum(p['catalog_entries'] for p in report['programs']),independent_courses=len(all_courses),test_accounts=[u['username'] for u in accounts.values()],credentials_file=str(credentials.relative_to(ROOT)),completed_at=datetime.now(timezone.utc).isoformat(),browser_opened=False)
    (output/'latest-demo-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    for client in clients.values():client.close()
    print('Latest-file local test seed completed. Account passwords are in the private var/seed/demo-credentials.txt file.',flush=True)


if __name__=='__main__':main()
