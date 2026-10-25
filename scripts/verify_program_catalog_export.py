"""Regenerate and check the local BDI example using authenticated HTTP exports."""
from io import BytesIO
import hashlib
import json
from pathlib import Path
import re
import time
import zipfile

from docx import Document
from dotenv import dotenv_values
import httpx
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]


def course_rows(document):
    return [row for table in document.tables if table.rows[0].cells[0].text=='رمز المقرر'
            and table.rows[0].cells[1].text=='اسم المقرر' for row in table.rows[1:]]


def verify_docx(raw,expected):
    document=Document(BytesIO(raw));rows=course_rows(document)
    assert len(rows)==len(expected),f'Expected {len(expected)} catalog rows, got {len(rows)}'
    assert {row.cells[0].text for row in rows}=={row['code'] for row in expected}
    assert {row.cells[1].text for row in rows}=={row['title'] for row in expected}
    text='\n'.join([p.text for p in document.paragraphs]+[c.text for t in document.tables for row in t.rows for c in row.cells])
    assert not any(token in text for token in ("'code':", "'credit_theoretical':", "'assessment_groups':", "'category':", '[{'))
    assert not re.search(r'\bTEST\b',text,re.I)
    return len(rows)


def main():
    values=dotenv_values(ROOT/'.env');base='http://127.0.0.1:8080'
    verification=ROOT/'var/verification/program-catalog';verification.mkdir(parents=True,exist_ok=True)
    output=ROOT/'output/program-self-study';output.mkdir(parents=True,exist_ok=True)
    with httpx.Client(base_url=base,timeout=120) as client:
        response=client.get('/api/v1/auth/csrf/');response.raise_for_status()
        client.headers['X-CSRFToken']=response.json()['csrfToken']
        response=client.post('/api/v1/auth/login/',json={'username':values['GALALA_ADMIN_USERNAME'],'password':values['GALALA_ADMIN_PASSWORD']},headers={'Origin':base});response.raise_for_status()
        response=client.get('/api/v1/auth/csrf/');response.raise_for_status();client.headers['X-CSRFToken']=response.json()['csrfToken']
        def call(method,path,body=None):
            response=client.request(method,'/api/v1'+path,json=body,headers={'Origin':base});response.raise_for_status();return response.json()
        programs=call('GET','/programs/');program=next(p for p in programs if p['code']=='BDI')
        study=next(s for s in call('GET','/studies/') if s.get('program')==program['id'])
        datasets=call('GET',f'/datasets/?study={study["id"]}')
        expected=[course for d in datasets if d['kind']=='course_catalog' and d['approved_revision']==d['revision'] and d.get('approved_by') for course in d['payload']['courses']]
        assert expected,'No reviewed catalog was selected in the BDI study.'
        previous_path=verification/'exports.json'
        previous_report=json.loads(previous_path.read_text()) if previous_path.exists() else {}
        original_id=previous_report.get('previous',{}).get('job_id') if previous_report.get('study_id')==study['id'] else None
        jobs=call('GET',f'/exports/?study_id={study["id"]}')
        old=next((job for job in jobs if job['id']==original_id),None) or next((job for job in jobs if job['kind']=='self-study' and job['format']=='zip' and job['status']=='succeeded'),None)
        previous={}
        if old:
            response=client.get(old['download_url']);response.raise_for_status()
            with zipfile.ZipFile(BytesIO(response.content)) as archive:
                document=Document(BytesIO(archive.read('report.docx')))
                previous={'job_id':old['id'],'pdf_pages':len(PdfReader(BytesIO(archive.read('report.pdf'))).pages),
                          'raw_course_objects_visible':any("'code':" in cell.text for t in document.tables for row in t.rows for cell in row.cells)}
        exports=[]
        for fmt in ('docx','pdf','zip'):
            job=call('POST','/exports/',{'study_id':study['id'],'kind':'self-study','scope':'study','format':fmt,'approved_only':study['status']=='approved'})
            for _ in range(240):
                job=call('GET',f'/exports/{job["id"]}/')
                if job['status']=='succeeded':break
                if job['status'] in ('failed','cancelled'):raise RuntimeError(f'Export failed: {job.get("error_code")} {job.get("error_message")}')
                time.sleep(1)
            else:raise RuntimeError('Export worker timed out')
            response=client.get(job['download_url']);response.raise_for_status()
            assert hashlib.sha256(response.content).hexdigest()==job['artifact_sha256']
            path=output/f'BDI_Program_Self_Study_2026_2027.{fmt}';path.write_bytes(response.content)
            check={'format':fmt,'id':job['id'],'path':str(path.relative_to(ROOT)),'download_url':job['download_url'],
                   'http_status':response.status_code,'sha256':job['artifact_sha256'],'content_type':response.headers['content-type']}
            if fmt=='docx':check['catalog_rows']=verify_docx(response.content,expected)
            elif fmt=='pdf':check['pages']=len(PdfReader(BytesIO(response.content)).pages)
            else:
                with zipfile.ZipFile(BytesIO(response.content)) as archive:
                    check['catalog_rows']=verify_docx(archive.read('report.docx'),expected)
                    check['review_catalog_rows']=verify_docx(archive.read('review.docx'),expected)
                    check['pages']=len(PdfReader(BytesIO(archive.read('report.pdf'))).pages)
                    check['renderer_version']=json.loads(archive.read('manifest.json'))['renderer_version']
            exports.append(check);print(f'BDI {fmt.upper()} downloaded and verified.',flush=True)
        report={'study_id':study['id'],'publishing_url':base+f'/studies/{study["id"]}/publishing','study_status':study['status'],
                'expected_catalog_courses':len(expected),'previous':previous,'exports':exports,'browser_opened':False}
        (verification/'exports.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        print(json.dumps({'catalog_courses':len(expected),'previous':previous,'new_pdf_pages':exports[1]['pages']},indent=2),flush=True)


if __name__=='__main__':main()
