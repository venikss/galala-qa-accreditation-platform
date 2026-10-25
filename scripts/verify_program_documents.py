"""Synthetic qualification/specification render checks; never opens a browser.

Run with the converter image, repository sources mounted at /app, and writable
/app/var/verification. Generated data is explicitly synthetic, not academic facts.
"""
import argparse,copy,io,json,os,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ.setdefault('DATABASE_ENGINE','sqlite');os.environ.setdefault('DJANGO_SETTINGS_MODULE','backend.config.settings')
import django
django.setup()
from pypdf import PdfReader
from backend.documents.registry import source_registry
from backend.documents.program_sources import QUALIFICATION_SOURCES,SPECIFICATION_SOURCES
from backend.documents.program import generate_program_document
from backend.documents.pdf import render_document
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stress',action='store_true');args=parser.parse_args()
OUTPUT=ROOT/'var/verification/program-documents';OUTPUT.mkdir(parents=True,exist_ok=True)
registry=source_registry();hashes={r['filename']:r['sha256'] for r in registry};checks=[]

def build(kind,key,data,required_codes=()):
    payload={'study':{'title':'SYNTHETIC VERIFICATION ONLY','program':{'name':'SYNTHETIC PROGRAM ONLY'},'faculty':{'name':'SYNTHETIC FACULTY ONLY'},'academic_year':'SYNTHETIC-2026'},'template_registry':registry,'datasets':[{'id':'synthetic-record','kind':kind.replace('-','_') if kind!='qualification-description' else 'qualification_description','period':'SYNTHETIC-2026','title':'SYNTHETIC RECORD ONLY','revision':1,'payload':data}],'kpis':[]}
    raw,manifest=generate_program_document(payload,kind);raw,pdf,pagination=render_document(raw)
    (OUTPUT/(key+'.docx')).write_bytes(raw);(OUTPUT/(key+'.pdf')).write_bytes(pdf)
    reader=PdfReader(io.BytesIO(pdf));text='\n'.join(page.extract_text() or '' for page in reader.pages)
    assert reader.pages and 'SYNTHETIC' in text,key
    assert 'CSE014' not in text,key
    assert all(code in text for code in required_codes),'Long-table content was lost: '+key
    checks.append({'document':key,'pages':len(reader.pages),'source_id':manifest.get('id'),'source_sha256':manifest.get('sha256'),'status':manifest.get('status'),'rendered':True,'synthetic_only':True,'pagination':pagination})

qualification={'source':'Synthetic verification only','qualification_name_ar':'مؤهل تجريبي للتحقق فقط','qualification_name_en':'SYNTHETIC QUALIFICATION ONLY','awarding_body':'SYNTHETIC FACULTY ONLY','academic_reference':'SYNTHETIC ACADEMIC STANDARD ONLY','council_date':'','council_reference':'','plos':[{'code':'SYN-P1','text':'SYNTHETIC OUTCOME ONLY'}],'curriculum':[{'code':'SYN101','title':'SYNTHETIC COURSE ONLY','course_type':'Compulsory','credit_hours':3,'prerequisites':'','outcomes':['SYN-P1']}],'nqf_alignment':[{'outcome_code':'SYN-P1','knowledge':True,'intellectual':True}]}
for key in QUALIFICATION_SOURCES:build('qualification-description',key,{**qualification,'layout_source':key})
specification={'source':'Synthetic verification only','mission':'SYNTHETIC MISSION ONLY','degree':'SYNTHETIC DEGREE ONLY','duration_years':4,'credit_hours':3,'academic_reference':'SYNTHETIC ACADEMIC STANDARD ONLY','plos':qualification['plos'],'curriculum':qualification['curriculum'],'components':[{'category':'Synthetic program requirements','courses':1,'credit_hours':3}],'aims':'SYNTHETIC AIMS ONLY','departments':'SYNTHETIC DEPARTMENT ONLY','coordinator':'SYNTHETIC COORDINATOR ONLY','teaching_methods':'SYNTHETIC TEACHING ONLY','assessment_methods':'SYNTHETIC ASSESSMENT ONLY'}
for key in SPECIFICATION_SOURCES:build('program-specification',key,{**specification,'layout_source':key})
build('program-report','annual-program-report-working',{'source':'Synthetic verification only','analysis':'SYNTHETIC ANALYSIS ONLY','strengths':'SYNTHETIC STRENGTHS ONLY','weaknesses':'SYNTHETIC WEAKNESSES ONLY','follow_up':'SYNTHETIC FOLLOW-UP ONLY'})
build('program-report','annual-program-report-arabic-working',{'source':'Synthetic verification only','report_language':'ar','analysis':'تحليل تجريبي للتحقق فقط','strengths':'نقاط قوة تجريبية','weaknesses':'فجوات تجريبية','follow_up':'متابعة تجريبية'})
if args.stress:
    long=copy.deepcopy(qualification);long['layout_source']='qualification-cs'
    long['plos']=[{'code':f'SYN-P{i:02d}','text':('SYNTHETIC LONG OUTCOME ONLY — وصف تجريبي للتحقق من توزيع النص '+str(i)+' ')*4} for i in range(20)]
    long['curriculum']=[{'code':f'SYN-C{i:03d}','title':('SYNTHETIC LONG COURSE ONLY — مقرر تجريبي للتحقق من التفاف النص '+str(i)+' ')*2,'course_type':'Compulsory','credit_hours':3,'prerequisites':'SYNTHETIC PREREQUISITE ONLY','outcomes':[long['plos'][i%20]['code']]} for i in range(60)]
    long['nqf_alignment']=[{'outcome_code':p['code'],'knowledge':True,'intellectual':True} for p in long['plos']]
    codes=[row['code'] for row in long['curriculum']]
    build('qualification-description','stress-qualification-60-courses-20-outcomes',long,codes)
    spec={**specification,'layout_source':'program-specification-bdi','credit_hours':180,'plos':long['plos'],'curriculum':long['curriculum'],'components':[{'category':'Synthetic required plan','courses':60,'credit_hours':180}]}
    build('program-specification','stress-specification-60-courses-20-outcomes',spec,codes)
assert hashes=={r['filename']:r['sha256'] for r in source_registry()},'Original reference files changed'
(OUTPUT/'verification.json').write_text(json.dumps({'original_sources_unchanged':True,'documents':checks},indent=2)+'\n');print(json.dumps(checks,indent=2))
