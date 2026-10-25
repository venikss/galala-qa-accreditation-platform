"""Supplied-template fidelity, program scope selection and atomic intake checks."""
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
import hashlib,json
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from docx import Document
from rest_framework.exceptions import ValidationError
from backend.apps.records.test_collection import WorkflowFixture
from backend.apps.records.models import AcademicImportPreview,AcademicImportCommit,RecordRevision
from backend.apps.academics.models import AcademicDataset
from backend.apps.academics.datasets import ProgramSpecification,QualificationDescription
from backend.documents.program import generate_program_document
from backend.documents.registry import ROOT,source_registry
from backend.documents.program_sources import QUALIFICATION_SOURCES
from backend.documents.errors import DocumentError


def qualification(source='qualification-cs'):
    return {'source':'Synthetic verification only','layout_source':source,'qualification_name_ar':'مؤهل تجريبي للتحقق فقط','qualification_name_en':'SYNTHETIC QUALIFICATION ONLY','awarding_body':'SYNTHETIC FACULTY','academic_reference':'SYNTHETIC ACADEMIC STANDARD','council_date':'','council_reference':'','plos':[{'code':'SYN-P1','text':'SYNTHETIC OUTCOME ONLY'}],'curriculum':[{'code':'SYN101','title':'SYNTHETIC COURSE ONLY','course_type':'Compulsory','credit_hours':3,'prerequisites':'','outcomes':['SYN-P1']}],'nqf_alignment':[{'outcome_code':'SYN-P1','knowledge':True}]}

def payload(data,kind='qualification_description'):
    return {'study':{'program':{'name':'SYNTHETIC PROGRAM'},'faculty':{'name':'SYNTHETIC FACULTY'}},'template_registry':source_registry(),'datasets':[{'id':'synthetic-record','kind':kind,'period':'SYNTHETIC-2026','title':'Synthetic record','revision':1,'approved_revision':1,'approved_by_id':'synthetic-reviewer','payload':data}]}

class ProgramDocumentTests(WorkflowFixture):
    def test_all_seven_qualification_templates_keep_untouched_package_parts_and_remove_examples(self):
        for key in QUALIFICATION_SOURCES:
            with self.subTest(source=key):
                data=qualification(key);source=next(r for r in source_registry() if r['id']==key)
                before=(ROOT/source['filename']).read_bytes();digest=hashlib.sha256(before).hexdigest()
                raw,manifest=generate_program_document(payload(data),'qualification-description')
                with ZipFile(BytesIO(before)) as old,ZipFile(BytesIO(raw)) as new:
                    self.assertEqual(set(old.namelist()),set(new.namelist()))
                    for part in old.namelist():
                        if part!='word/document.xml':self.assertEqual(old.read(part),new.read(part),part)
                    xml=new.read('word/document.xml').decode()
                    self.assertIn('SYNTHETIC QUALIFICATION ONLY',xml);self.assertIn('SYN101',xml)
                    self.assertNotIn('CSE014',xml);self.assertNotIn('Faculty council number 16',xml)
                    self.assertNotIn('NARS for computing and information October',xml)
                self.assertEqual(hashlib.sha256((ROOT/source['filename']).read_bytes()).hexdigest(),digest)
                self.assertEqual(manifest['sha256'],digest)
    def test_qualification_rejects_unknown_outcomes_duplicates_and_foreign_template_path(self):
        for mutate in ('outcome','duplicate','source'):
            data=qualification()
            if mutate=='outcome':data['curriculum'][0]['outcomes']=['UNKNOWN']
            elif mutate=='duplicate':data['curriculum']*=2
            else:data['layout_source']='../../secret'
            with self.assertRaises(ValueError):QualificationDescription.model_validate(data)
    def test_academic_annex_renders_nested_curriculum_as_readable_tables(self):
        from backend.documents.selfstudy import _dataset_table
        document=Document();_dataset_table(document,{'payload':qualification()})
        text='\n'.join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
        self.assertIn('SYN101',text);self.assertIn('SYN-P1',text);self.assertIn('اسم المؤهل بالعربية',text)
        self.assertNotIn("'credit_hours':",text);self.assertNotIn('qualification-cs',text)

    def test_dataset_validation_errors_hide_submitted_values_and_localize_by_field(self):
        response=self.preview_invalid_dataset()
        self.assertEqual(response.status_code,400)
        self.assertEqual(response.json()['curriculum.0.credit_hours'],['Input should be greater than 0'])
        self.assertNotIn('https://errors.pydantic',str(response.data));self.assertNotIn('SYNTHETIC QUALIFICATION ONLY',str(response.data))

    def preview_invalid_dataset(self):
        data=qualification();data['curriculum'][0]['credit_hours']=0
        return self.client.post('/api/v1/datasets/',{'workspace':str(self.workspace.pk),'kind':'qualification_description','code':'INVALID','title':'Synthetic','period':'2026','payload':data},format='json')

    def test_program_export_rejects_ambiguous_periods_and_foreign_record_selection(self):
        value=payload(qualification());value['datasets'].append({**value['datasets'][0],'id':'second','period':'OTHER'})
        with self.assertRaises(DocumentError):generate_program_document(value,'qualification-description')
        with self.assertRaises(DocumentError):generate_program_document(value,'qualification-description',dataset_id='foreign')
        raw,_=generate_program_document(value,'qualification-description',dataset_id='second');self.assertTrue(raw.startswith(b'PK'))
    def test_approved_qualification_requires_council_and_complete_nqf_alignment(self):
        value=payload(qualification())
        with self.assertRaises(DocumentError):generate_program_document(value,'qualification-description',approved=True)
        value['datasets'][0]['payload'].update(council_date='SYNTHETIC DATE ONLY',council_reference='SYNTHETIC COUNCIL ONLY')
        raw,_=generate_program_document(value,'qualification-description',approved=True);self.assertTrue(raw.startswith(b'PK'))

    def test_nqf_non_applicability_is_explicit_reasoned_and_preserved(self):
        data=qualification();data.update(nqf_required=False,nqf_alignment=[])
        with self.assertRaises(ValueError):QualificationDescription.model_validate(data)
        data.update(nqf_exemption_reason='SYNTHETIC adopted-standard applicability decision',council_date='SYNTHETIC DATE',council_reference='SYNTHETIC DECISION')
        raw,_=generate_program_document(payload(data),'qualification-description',approved=True)
        with ZipFile(BytesIO(raw)) as package:self.assertIn(b'SYNTHETIC adopted-standard applicability decision',package.read('word/document.xml'))

    def test_source_hash_changes_cannot_silently_change_a_frozen_export(self):
        value=payload(qualification());next(r for r in value['template_registry'] if r['id']=='qualification-cs')['sha256']='0'*64
        with self.assertRaises(DocumentError):generate_program_document(value,'qualification-description')
    def test_source_aligned_specification_reconciles_hours_and_outcome_mappings(self):
        base={'source':'Synthetic','mission':'Synthetic mission','degree':'Synthetic degree','duration_years':4,'credit_hours':3,'academic_reference':'Synthetic reference','plos':[{'code':'P1','text':'Synthetic outcome'}],'components':[{'category':'Synthetic program requirements','courses':1,'credit_hours':3}],'curriculum':[{'code':'SYN101','title':'Synthetic course','course_type':'Compulsory','credit_hours':3,'outcomes':['P1']}]}
        raw,manifest=generate_program_document(payload(base,'program_specification'),'program-specification')
        paragraphs='\n'.join(p.text for p in Document(BytesIO(raw)).paragraphs)
        self.assertIn('8 Program Key Performance Indicators',paragraphs);self.assertIn('Unapproved draft',paragraphs)
        self.assertEqual(manifest['id'],'program-specification-bdi')
        with self.assertRaises(DocumentError):generate_program_document(payload(base,'program_specification'),'program-specification',approved=True)
        bad=deepcopy(base);bad['components'][0]['credit_hours']=2
        with self.assertRaises(ValueError):ProgramSpecification.model_validate(bad)
    def test_qualification_record_uses_existing_workspace_review_and_scope_guards(self):
        response=self.client.post('/api/v1/datasets/',{'workspace':str(self.workspace.pk),'kind':'qualification_description','code':'Q1','title':'Synthetic qualification','period':'2026','payload':qualification()},format='json')
        self.assertEqual(response.status_code,201,response.data)
        row=self.review('datasets',response.json());self.assertEqual(row['approved_revision'],1)
        selected=self.select('datasets',row);self.assertEqual(selected.status_code,201,selected.data)

class AcademicIntakeTests(WorkflowFixture):
    def row(self,code='PROFILE',**extra):return {'kind':'profile','code':code,'title':'Synthetic profile','period':'2026','payload':{'source':'Synthetic source','mission':'Synthetic mission'},**extra}
    def preview(self,rows):return self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/import-preview/',{'rows':rows},format='json')
    def commit(self,id):return self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/import-commit/',{'preview_id':id},format='json')
    def test_preview_is_non_mutating_and_commit_is_idempotent_draft_creation(self):
        result=self.preview([self.row()]);self.assertEqual(result.status_code,200,result.data);self.assertTrue(result.json()['valid']);self.assertFalse(AcademicDataset.objects.exists())
        one=self.commit(result.json()['preview_id']);two=self.commit(result.json()['preview_id'])
        self.assertEqual(one.status_code,201,one.data);self.assertEqual(one.json()['record_ids'],two.json()['record_ids'])
        self.assertEqual(AcademicDataset.objects.count(),1);self.assertEqual(AcademicImportCommit.objects.count(),1)
        row=AcademicDataset.objects.get();self.assertIsNone(row.approved_revision);self.assertEqual(row.assigned_to,self.author);self.assertEqual(row.history.count(),1);self.assertEqual(RecordRevision.objects.filter(resource='datasets').count(),1)
    def test_row_errors_and_duplicate_batch_identities_create_no_partial_records(self):
        for rows in ([self.row(),self.row()],[self.row(),self.row('BAD',payload={'source':'Synthetic'})]):
            response=self.preview(rows);self.assertEqual(response.status_code,200,response.data);self.assertFalse(response.json()['valid']);self.assertTrue(response.json()['errors']);self.assertFalse(AcademicDataset.objects.exists())
        self.assertFalse(AcademicImportPreview.objects.exists())
    def test_commit_revalidates_after_another_record_was_created(self):
        preview=self.preview([self.row('A'),self.row('B')]).json()
        AcademicDataset.objects.create(workspace=self.workspace,kind='profile',code='B',title='Concurrent',period='2026',payload={'source':'Synthetic','mission':'Synthetic'},created_by=self.author)
        response=self.commit(preview['preview_id']);self.assertEqual(response.status_code,400,response.data);self.assertEqual(AcademicDataset.objects.count(),1);self.assertFalse(AcademicImportCommit.objects.exists())
    def test_csv_normalizes_bounded_rows_without_evaluating_cells(self):
        raw=b'kind,code,title,period,source,mission\nprofile,CSV1,Synthetic,2026,Synthetic source,Synthetic mission\n'
        file=SimpleUploadedFile('synthetic.csv',raw,'text/csv')
        result=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/import-preview/',{'file':file},format='multipart')
        self.assertEqual(result.status_code,200,result.data);self.assertTrue(result.json()['valid']);self.assertEqual(result.json()['rows'][0]['code'],'CSV1')
        self.assertFalse(AcademicDataset.objects.exists())
    def test_ownership_and_approval_cannot_be_imported(self):
        for field in ('workspace','study','approved_revision','created_by'):
            response=self.preview([{**self.row(),field:'forged'}]);self.assertEqual(response.status_code,400,response.data)
    def test_expired_preview_and_viewer_cannot_commit(self):
        from django.utils import timezone
        from datetime import timedelta
        value=self.preview([self.row()]).json()
        AcademicImportPreview.objects.filter(pk=value['preview_id']).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.commit(value['preview_id']).status_code,400)
        self.client.force_authenticate(self.viewer);self.assertEqual(self.preview([self.row()]).status_code,403)
        self.client.force_authenticate(self.outsider);self.assertEqual(self.preview([self.row()]).status_code,404)
    def test_size_and_count_limits_are_enforced(self):
        self.assertEqual(self.preview([self.row(str(i)) for i in range(501)]).status_code,400)
        self.assertEqual(self.preview([self.row(payload={'source':'x'*2200000,'mission':'Synthetic'})]).status_code,400)

class AnnualReportTests(WorkflowFixture):
    def test_annual_report_uses_reviewed_exact_period_records_and_explicit_working_status(self):
        data={'source':'Synthetic source','analysis':'SYNTHETIC ANNUAL ANALYSIS','strengths':'Synthetic strengths','weaknesses':'Synthetic gaps','follow_up':'Synthetic next actions'}
        value=payload(data,'program_report');value['datasets'][0]['period']='2026'
        student={'source':'Synthetic student source','cohort':'Synthetic cohort','admitted':5,'enrolled':5,'progressed':4,'completed':1,'withdrew':0,'surveyed_graduates':1,'employed':1,'boundary_definition':'Synthetic count boundary'}
        row={'id':'student1','kind':'students','code':'KEEP2026','title':'Synthetic reviewed cohort','period':'2026','revision':1,'approved_revision':1,'approved_by_id':'synthetic-reviewer','payload':student}
        value['datasets'] += [row,{**row,'id':'other','code':'POISONOTHER','title':'POISON OTHER PERIOD','period':'2025'},{**row,'id':'draft','code':'POISONDRAFT','title':'POISON UNREVIEWED','approved_revision':None}]
        raw,manifest=generate_program_document(value,'program-report')
        doc=Document(BytesIO(raw));text='\n'.join([p.text for p in doc.paragraphs]+[c.text for t in doc.tables for r in t.rows for c in r.cells])
        self.assertIn('KEEP2026',text);self.assertNotIn('POISON',text);self.assertIn('10 Improvement plan and recommendations',text)
        self.assertEqual(manifest['status'],'structured_working_layout_requires_university_template_acceptance')
        from backend.documents.contents import contents_fields
        self.assertEqual(len(contents_fields(raw)),11)
        value['datasets'][0]['payload']['report_language']='ar';raw,_=generate_program_document(value,'program-report')
        self.assertIn('التقرير السنوي للبرنامج','\n'.join(p.text for p in Document(BytesIO(raw)).paragraphs))
