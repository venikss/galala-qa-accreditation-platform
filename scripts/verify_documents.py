"""Headless conversion smoke test; writes synthetic artifacts only, never opens a viewer.

Run in the converter container with var/verification mounted and a synthetic
course JSON at var/verification/synthetic_course.json. Inspect the output files
manually after the automated structure and page-budget checks pass.
"""
import copy
import io
import json
import os
from pathlib import Path
import socket
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('DATABASE_ENGINE','sqlite')
os.environ.setdefault('DJANGO_SETTINGS_MODULE','backend.config.settings')
import django
django.setup()
from backend.documents.pdf import convert_to_pdf,render_document
from backend.documents.registry import source_registry
from backend.documents.selfstudy import generate_report, selected_payload
from backend.documents.course import GENERATORS
from backend.generators.common import DEFAULT_LOGO_PATH
from backend.models.course_data import FullCourseData
from pypdf import PdfReader

OUTPUT = ROOT/'var/verification'
OUTPUT.mkdir(parents=True,exist_ok=True)
checks = []
for kind,framework_type in [('self-study','institutional'),('review','institutional'),('self-study','program'),('review','program')]:
    catalog = json.loads((ROOT/f'frameworks/{framework_type}-accreditation-2025.json').read_text())
    payload = {'framework':catalog,'study':{'title':'SYNTHETIC VERIFICATION ONLY - اختبار تقني فقط','faculty':{'name':'Synthetic faculty'},'program':{'name':'Synthetic program'} if framework_type=='program' else None,'academic_year':'2026 TEST','profile':'faculty_without_postgraduate'},'sections':[{'key':k,'title':k,'content':'اختبار تقني ببيانات مصطنعة - لا يمثل معلومات الجامعة','order':i} for i,k in enumerate(('profile','methodology','executive_summary','conclusion','teams'))], 'responses':[], 'evidence':[],'evidence_links':[],'applicability':[], 'template_registry':source_registry()}
    for standard in catalog['standards']:
        for indicator in standard['indicators']:
            payload['responses'].append({'indicator_id':indicator['id'],'narrative':'بيانات مصطنعة للتحقق من تنسيق التقرير فقط. يجب إدخال بيانات وأدلة فعلية قبل المراجعة.','strengths':'اختبار تقني فقط','weaknesses':'لم تجمع بيانات فعلية','compliance':'unassessed'})
            payload['applicability'].append({'indicator_id':indicator['id'],'applicable':str(standard['code'])!='11','reason':'Source-template scope' if str(standard['code'])=='11' else ''})
    payload = selected_payload(payload)
    content,template = generate_report(payload,kind=kind)
    limits={str(s['code']):template.get('standard_narrative_max_pages',{}).get(str(s['code'])) for s in payload['framework']['standards']}
    limits={k:v for k,v in limits.items() if v is not None}
    content,pdf,pagination=render_document(content,max_pages=template.get('max_pages'),standard_limits=limits)
    name=f'synthetic-{framework_type}-{kind}'
    (OUTPUT/f'{name}.docx').write_bytes(content);(OUTPUT/f'{name}.pdf').write_bytes(pdf)
    reader=PdfReader(io.BytesIO(pdf))
    checks.append({'document':name,'pages':len(reader.pages),'named_destinations':len(reader.named_destinations),'page_budgets_verified':limits,'pagination':pagination})
fixture=OUTPUT/'synthetic_course.json'
if fixture.exists():
    data=FullCourseData.model_validate(json.loads(fixture.read_text()))
    for key,(generator,_,_) in GENERATORS.items():
        content=generator.generate(data,DEFAULT_LOGO_PATH.read_bytes())
        pdf=convert_to_pdf(content)
        (OUTPUT/f'synthetic-{key}.docx').write_bytes(content);(OUTPUT/f'synthetic-{key}.pdf').write_bytes(pdf)
        checks.append({'document':key,'pages':len(PdfReader(io.BytesIO(pdf)).pages)})
if os.environ.get('VERIFY_CLAMAV_HOST'):
    def scan(raw):
        with socket.create_connection((os.environ['VERIFY_CLAMAV_HOST'],3310),timeout=30) as connection:
            connection.sendall(b'zINSTREAM\0'+struct.pack('!I',len(raw))+raw+struct.pack('!I',0))
            return connection.recv(4096).decode().strip('\0')
    clean=scan(b'SYNTHETIC CLEAN VERIFICATION FILE')
    # Standard harmless antivirus test signature, kept in memory only.
    signature=b'X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*'
    blocked=scan(signature)
    assert clean=='stream: OK' and 'FOUND' in blocked,(clean,blocked)
    checks.append({'clamav_clean_accepted':True,'clamav_eicar_rejected':True})
(OUTPUT/'verification.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
