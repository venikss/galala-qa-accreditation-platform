"""Polish existing seed data and populate the full faculty self-study without resetting user data."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import zipfile
import httpx
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.faculty_demo_content import SECTIONS,CONTEXT,STRENGTHS,WEAKNESSES,indicator_narrative,roster


def main():
    seed_path=ROOT/'var/seed/latest-demo-report.json';seed=json.loads(seed_path.read_text());values=dotenv_values(ROOT/'.env');base='http://127.0.0.1:8080'
    checkpoint=ROOT/'var/seed/presentation-migration.json';previous=json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
    if previous.get('seed_completed_at')==seed['completed_at']:migration=previous['migration']
    else:
        result=subprocess.run(['docker','compose','exec','-T','api','python','manage.py','polish_demo_data','--seed-report-stdin'],input=json.dumps(seed),text=True,capture_output=True,cwd=ROOT)
        if result.returncode:raise RuntimeError(result.stderr[-6000:])
        migration=json.loads(result.stdout.splitlines()[-1]);checkpoint.write_text(json.dumps({'seed_completed_at':seed['completed_at'],'migration':migration},indent=2)+'\n')
    credentials_path=ROOT/'var/seed/demo-credentials.txt';text=credentials_path.read_text()
    for old,new in migration['renamed_accounts'].items():text=text.replace(old,new)
    text=text.replace('LOCAL TEST ACCOUNTS ONLY','Local demonstration accounts');credentials_path.write_text(text)
    passwords={};username=None
    for line in text.splitlines():
        if re.match(r'^(Qa|Author|Reviewer|Viewer): ',line):username=line.split(': ',1)[1]
        elif line.startswith('Password: ') and username:passwords[username]=line.split(': ',1)[1]
    clients={}
    def login(role,username,password):
        c=httpx.Client(base_url=base,timeout=120);clients[role]=c
        csrf=c.get('/api/v1/auth/csrf/');csrf.raise_for_status();c.headers['X-CSRFToken']=csrf.json()['csrfToken']
        response=c.post('/api/v1/auth/login/',json={'username':username,'password':password},headers={'Origin':base});response.raise_for_status()
        csrf=c.get('/api/v1/auth/csrf/');csrf.raise_for_status();c.headers['X-CSRFToken']=csrf.json()['csrfToken']
    def call(role,method,path,body=None,revision=None,files=None):
        h={'Origin':base}
        if revision is not None:h['If-Match']=str(revision)
        r=clients[role].request(method,'/api/v1'+path,headers=h,**({'data':body,'files':files} if files else {'json':body}))
        if r.is_error:raise RuntimeError(f'{method} {path}: {r.status_code}: {r.text[:1600]}')
        return r.json() if r.status_code!=204 else None
    login('admin',values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD'])
    login('qa','qa.coordinator',passwords['qa.coordinator']);login('reviewer','qa.reviewer',passwords['qa.reviewer'])
    for role in clients:call(role,'PATCH','/notification-preferences/',{'email_enabled':False})
    studies=call('qa','GET','/studies/');study=next(s for s in studies if s['program'] is None)
    study_id=study['id'];faculty=study['faculty'];framework=next(f for f in call('qa','GET','/frameworks/') if f['id']==study['framework']);standards=framework['catalog']['standards']
    if '--exports-only' in sys.argv:
        publish_faculty_demo(call,clients,study_id,standards,migration,seed,seed_path,base)
        return
    if study['status']=='approved':
        call('qa','POST',f'/studies/{study_id}/amend/',{},study['revision']);study=call('qa','GET',f'/studies/{study_id}/')
    call('qa','PATCH',f'/studies/{study_id}/',{'title':'الدراسة الذاتية لكلية علوم وهندسة الحاسب 2026/2027','cycle':'الدورة المؤسسية 2026/2027'},study['revision'])
    def evidence(code,title,filename,raw):
        existing=next((e for e in call('qa','GET',f'/evidence/?study={study_id}') if e['code']==code),None)
        if existing:return existing,existing['versions'][-1] if len(existing['versions'])==1 else next(v for v in existing['versions'] if v['scan_status']=='accepted')
        row=call('qa','POST','/evidence/',{'study':study_id,'code':code,'title':title,'issuer':'وحدة ضمان الجودة','coverage_period':'2026/2027'},files={'file':(filename,raw,'text/plain')})
        for _ in range(90):
            row=call('qa','GET',f'/evidence/{row["id"]}/');version=row['versions'][0]
            if version['scan_status']=='accepted':return row,version
            if version['scan_status']=='rejected':raise RuntimeError('Faculty source rejected by scanner')
            time.sleep(1)
        raise RuntimeError('Faculty source scan timeout')
    # Every requirement gets a source reference; the source file contains the
    # actual indicator/requirement text and corresponding review material.
    sources={};links=call('qa','GET',f'/evidence-links/?study={study_id}');linked={(r['indicator_id'],r['requirement_id']) for r in links}
    existing_responses={r['indicator_id']:r for r in call('qa','GET',f'/responses/?study={study_id}')}
    for standard in standards:
        lines=[standard['titleAr'],'العام الأكاديمي 2026/2027',CONTEXT[str(standard['code'])]]
        for indicator in standard['indicators']:
            lines.extend([indicator['code']+' '+indicator['titleAr'],indicator_narrative(standard,indicator)])
            for requirement in indicator.get('requirements',[]):lines.append(requirement['id']+' — '+requirement.get('labelAr',requirement.get('labelEn',''))+' — تم تحديد مسؤول المتابعة وموعد المراجعة ومصدر السجل.')
        _,version=evidence('FAC-S'+standard['code'],'ملف أدلة معيار '+standard['code']+' — '+standard['titleAr'],'faculty-standard-'+standard['code']+'.txt','\n\n'.join(lines).encode())
        sources[str(standard['code'])]=version
        for index,indicator in enumerate(standard['indicators']):
            answers={r['id']:{'notes':'راجع ملف المعيار والسجلات الداعمة للفترة المرجعية.','not_applicable':False} for r in indicator.get('requirements',[])}
            body={'study':study_id,'indicator_id':indicator['id'],'narrative':indicator_narrative(standard,indicator),'strengths':STRENGTHS,'weaknesses':WEAKNESSES,'compliance':'partial' if index==len(standard['indicators'])-1 else 'fulfilled','requirement_answers':answers}
            previous=existing_responses.get(indicator['id'])
            call('qa','PATCH' if previous else 'POST',f'/responses/{previous["id"]}/' if previous else '/responses/',body,previous['revision'] if previous else None)
            for requirement in indicator.get('requirements',[]):
                if (indicator['id'],requirement['id']) not in linked:call('qa','POST','/evidence-links/',{'study':study_id,'indicator_id':indicator['id'],'requirement_id':requirement['id'],'evidence_version':version['id']})
        print('Prepared faculty standard '+standard['code'],flush=True)
    sections={r['key']:r for r in call('qa','GET',f'/sections/?study={study_id}')}
    for order,(key,(title,content)) in enumerate(SECTIONS.items()):
        body={'study':study_id,'key':key,'title':title,'content':content,'order':order};previous=sections.get(key)
        call('qa','PATCH' if previous else 'POST',f'/sections/{previous["id"]}/' if previous else '/sections/',body,previous['revision'] if previous else None)
    staff=roster();buffer=io.StringIO();writer=csv.writer(buffer);writer.writerow(['الرمز','الاسم','المؤهل','التعيين','العبء التدريسي','ساعات التنمية'])
    for row in staff:writer.writerow(list(row.values()))
    _,staff_version=evidence('FAC-STAFF','سجل أعضاء هيئة التدريس','faculty-staff-roster.csv',buffer.getvalue().encode('utf-8-sig'))
    datasets={d['code']:d for d in call('qa','GET',f'/datasets/?study={study_id}')}
    def dataset(kind,code,title,payload,source='1'):
        body={'study':study_id,'kind':kind,'code':code,'title':title,'period':'2026/2027','payload':{'source':'سجلات الكلية ووحدة ضمان الجودة 2026/2027','evidence_versions':[sources[source]['id']],**payload}}
        previous=datasets.get(code)
        row=call('qa','PATCH' if previous else 'POST',f'/datasets/{previous["id"]}/' if previous else '/datasets/',body,previous['revision'] if previous else None)
        call('reviewer','POST',f'/datasets/{row["id"]}/approve/',{},row['revision'])
    dataset('profile','FAC-PROFILE','رسالة الكلية ورؤيتها وحوكمتها',{'mission':'إعداد خريجين يمتلكون المعرفة والمهارات المهنية والقدرة على الابتكار وخدمة المجتمع.','vision':'التميز في التعليم والبحث العلمي والتطبيقات الرقمية.','establishment':'كلية علوم وهندسة الحاسب — جامعة الجلالة','academic_units':'سبعة برامج أكاديمية ووحدة ضمان الجودة ولجان التعليم والبحث وخدمة المجتمع.','governance':'مجلس الكلية والمجالس الأكاديمية ولجان البرامج والامتحانات.'})
    for i,(name,role,responsibility) in enumerate([('مريم حسن','منسق الجودة','تنسيق الدراسة ومتابعة مؤشرات الخطة.'),('عمر عادل','منسق التعليم والتقييم','مراجعة ملفات المقررات والتقييم.'),('نور أحمد','رئيس المراجعة المستقلة','التحقق من الأدلة واتساق الأحكام.'),('سارة مصطفى','منسق الإحصاءات','تجميع البيانات وتحليل الاستبانات.')]):dataset('team',f'FAC-TEAM-{i+1}',name,{'name':name,'role':role,'affiliation':'كلية علوم وهندسة الحاسب','responsibilities':responsibility},'3')
    for program in seed['programs']:
        dataset('students','FAC-STUDENTS-'+program['code'],'إحصاءات طلاب برنامج '+program['code'],{'cohort':program['code'],'admitted':80,'enrolled':300,'progressed':270,'completed':65,'withdrew':10,'surveyed_graduates':50,'employed':39,'boundary_definition':'المقيدون في بداية العام؛ الخريجون خلال الفترة؛ مؤشرات التقدم والتخرج فئات متداخلة ولا تجمع كأنها فئات مستقلة.'},'9')
        dataset('resources','FAC-RESOURCES-'+program['code'],'موارد برنامج '+program['code'],{'category':'معامل تعليمية','facility':'معامل '+program['code'],'capacity':90,'budget':1200000,'currency':'EGP','safety_review':'استكمال الفحص الدوري واشتراطات الإخلاء والصيانة.'},'6')
    dataset('students','FAC-STUDENTS-PG','إحصاءات الدراسات العليا',{'cohort':'الدراسات العليا','admitted':24,'enrolled':60,'progressed':54,'completed':10,'withdrew':2,'surveyed_graduates':0,'employed':0,'boundary_definition':'فوج الدراسات العليا منفصل عن البكالوريوس؛ يضم 48 طالب ماجستير و12 طالب دكتوراه.'},'11')
    for row in staff:dataset('staff','FAC-'+row['code'],row['name'],{'staff_code':row['code'],'qualification':row['qualification'],'appointment':row['appointment'],'teaching_load_hours':row['teaching_load_hours'],'development_hours':row['development_hours'],'evidence_versions':[staff_version['id']]},'4')
    print('Prepared faculty profile, teams, student cohorts, resource records and 84 staff records.',flush=True)
    existing_kpis={r['code']:r for r in call('qa','GET',f'/kpis/?study={study_id}')}
    for code,title,baseline,target,actual in [('SAT','رضا الطلاب',82,85,86),('EMP','توظيف الخريجين',74,80,78),('GRAD','التخرج في الوقت المحدد',85,90,88),('PUB','المنشورات العلمية',85,100,96),('PROJ','المشروعات البحثية النشطة',24,30,28),('LAB','استخدام المعامل',76,85,81)]:
        if 'FAC-'+code not in existing_kpis:call('qa','POST','/kpis/',{'study':study_id,'code':'FAC-'+code,'title':title,'unit':'عدد' if code in ('PUB','PROJ') else '%','baseline':baseline,'target':target,'actual':actual,'period':'2026/2027','source':'سجلات الأداء واستبانات الكلية','definition':'مؤشر مجمع للفترة المرجعية؛ تراجع طريقة الحساب ومجتمع القياس سنوياً.'})
    qa_user=call('qa','GET','/auth/me/');actions=call('qa','GET',f'/actions/?study={study_id}')
    for code,title,deadline,target in [('1','استكمال متابعة أهداف الخطة','2027-02-28','توثيق تقرير متابعة لكل هدف.'),('7','توحيد ملفات المقررات','2027-03-31','استكمال المراجعة الدورية للملفات.'),('9','تعزيز متابعة الخريجين والتوظيف','2027-05-31','رفع التوظيف إلى 80%.'),('10','دعم النشر والمشروعات البحثية','2027-06-30','بلوغ 100 منشور و30 مشروعاً.')]:
        if not any(a['title']==title for a in actions):call('qa','POST','/actions/',{'study':study_id,'title':title,'description':'متابعة نتائج تقويم المعيار '+code+' وتنفيذ إجراءات التحسين.','owner':qa_user['id'],'assigned_to':qa_user['id'],'deadline':deadline,'target':target,'status':'in_progress','resources':'فرق المعايير والموازنة المخصصة لخطة التحسين.'})
    surveys=call('qa','GET',f'/surveys/?study={study_id}')
    for title,audience,invited,responses,findings in [('رضا الطلاب','طلاب الكلية',2100,1680,'بلغت نسبة الرضا 86% مع أولوية لزيادة التطبيقات العملية.'),('متابعة الخريجين','خريجو البرامج',350,280,'بلغ التوظيف 78% مع حاجة إلى دعم التدريب المهني.'),('رضا العاملين','أعضاء هيئة التدريس والعاملون',119,102,'توضح النتائج تحسناً في التواصل وفرصاً لتطوير الخدمات الإدارية.')]:
        if not any(s['title']==title for s in surveys):call('qa','POST','/surveys/',{'study':study_id,'title':title,'audience':audience,'period':'2026/2027','invited':invited,'responses':responses,'instrument_version':'2026-v1','findings':findings,'limitations':'تعكس النتائج المشاركين في الاستبانة ولا تمثل بالضرورة جميع الفئات.','follow_up':'مراجعة النتائج مع فرق البرامج وتحديث خطة التحسين.'})
    current=call('qa','GET',f'/studies/{study_id}/');rules=[]
    for kind,count in [('profile',1),('team',4),('students',8),('staff',84),('resources',7)]:rules.append({'key':'faculty-'+kind,'title':'سجلات '+kind,'resource':'datasets','dataset_kind':kind,'periods':[{'academic_year':'2026/2027','semester':'year'}],'minimum':count})
    call('qa','PUT',f'/studies/{study_id}/collection-plan/',{'rationale':'يشمل نطاق التجميع بيانات الكلية والفرق والطلاب وأعضاء هيئة التدريس والموارد للفترة المرجعية.','rules':rules},current['revision'])
    current=call('qa','GET',f'/studies/{study_id}/');call('reviewer','POST',f'/studies/{study_id}/collection-plan/confirm/',{'comment':'راجعت اللجنة استقلال البيانات واتساق الفترة ونطاق السجلات المطلوبة.'},current['revision'])
    publish_faculty_demo(call,clients,study_id,standards,migration,seed,seed_path,base)


def publish_faculty_demo(call,clients,study_id,standards,migration,seed,seed_path,base):
    current=call('qa','GET',f'/studies/{study_id}/')
    if current['status']=='approved':call('qa','POST',f'/studies/{study_id}/amend/',{},current['revision'])
    ready=call('qa','GET',f'/studies/{study_id}/readiness/')
    if not ready['ready']:raise RuntimeError('Faculty readiness failed: '+json.dumps(ready,ensure_ascii=False)[:3000])
    current=call('qa','GET',f'/studies/{study_id}/');call('qa','POST',f'/studies/{study_id}/submit/',{},current['revision']);call('reviewer','POST',f'/studies/{study_id}/approve/',{'comment':'اكتملت مراجعة السجلات والأدلة واتساق البيانات وخطة التحسين.'},current['revision'])
    output=ROOT/'output/faculty-self-study';output.mkdir(parents=True,exist_ok=True);exports=[]
    for fmt in ('docx','pdf','zip'):
        job=call('admin','POST','/exports/',{'study_id':study_id,'kind':'self-study','scope':'study','format':fmt,'approved_only':True})
        for _ in range(240):
            job=call('admin','GET',f'/exports/{job["id"]}/')
            if job['status']=='succeeded':break
            if job['status'] in ('failed','cancelled'):raise RuntimeError('Faculty export failed: '+str(job.get('error_code'))+' '+str(job.get('error_message')))
            time.sleep(1)
        else:raise RuntimeError('Faculty export worker timed out')
        r=clients['admin'].get(job['download_url']);r.raise_for_status();assert hashlib.sha256(r.content).hexdigest()==job['artifact_sha256']
        path=output/('Galala_Faculty_Self_Study_2026_2027.'+fmt);path.write_bytes(r.content)
        exports.append({'id':job['id'],'format':fmt,'path':str(path.relative_to(ROOT)),'sha256':job['artifact_sha256'],'download_url':job['download_url']})
        print('Faculty '+fmt.upper()+' downloaded and checksum verified.',flush=True)
    report={'schema':'faculty-demo/v1','simulated':True,'academic_verification_required':True,'visible_test_prefixes':False,'study_id':study_id,'study_url':base+'/studies/'+study_id,'publishing_url':base+'/studies/'+study_id+'/publishing','standards':len(standards),'indicators':ready['total'],'ready_indicators':ready['ready_count'],'evidence_links':len(call('qa','GET',f'/evidence-links/?study={study_id}')),'staff_records':84,'datasets':len(call('qa','GET',f'/datasets/?study={study_id}')),'exports':exports,'migration':migration,'browser_opened':False}
    (ROOT/'var/seed/faculty-demo-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    if not seed.get('course_previews_clean'):
        refresh_course_previews(call,clients,seed)
    seed['presentation_updated']=True;seed['test_accounts']=list(migration['renamed_accounts'].values());seed['faculty_demo']=report;seed_path.write_text(json.dumps(seed,indent=2,ensure_ascii=False)+'\n')
    for c in clients.values():c.close()
    print('Faculty self-study is complete and downloadable.',flush=True)


def refresh_course_previews(call,clients,seed):
    """Replace the seed manifest's current preview links, retaining old export jobs."""
    program=next(p for p in seed['programs'] if p['code']=='AIE')
    entry=next(c for c in program['course_scenarios'] if c['state']=='complete_file_approved')
    course=call('admin','GET',f'/courses/{entry["id"]}/')
    output=ROOT/'output/course-file';output.mkdir(parents=True,exist_ok=True);exports=[]
    for kind,fmt in [('course-spec','pdf'),('course-package','zip')]:
        job=call('admin','POST','/exports/',{'workspace_id':course['workspace'],'scope':'course','course_id':course['id'],'kind':kind,'format':fmt,'approved_only':True})
        for _ in range(240):
            job=call('admin','GET',f'/exports/{job["id"]}/')
            if job['status']=='succeeded':break
            if job['status'] in ('failed','cancelled'):raise RuntimeError('Course preview export failed: '+str(job.get('error_code'))+' '+str(job.get('error_message')))
            time.sleep(1)
        else:raise RuntimeError('Course preview export worker timed out')
        response=clients['admin'].get(job['download_url']);response.raise_for_status()
        assert hashlib.sha256(response.content).hexdigest()==job['artifact_sha256']
        path=output/f'{course["course_code"]}_{kind}.{fmt}';path.write_bytes(response.content)
        exports.append({'id':job['id'],'kind':kind,'format':fmt,'sha256':job['artifact_sha256'],'download_url':job['download_url'],'path':str(path.relative_to(ROOT))})
        print('Clean course '+fmt.upper()+' preview downloaded and checksum verified.',flush=True)
    seed['exports']=exports;seed['course_previews_clean']=True

if __name__=='__main__':main()
