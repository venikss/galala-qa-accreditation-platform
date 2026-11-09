"""Synthetic course lifecycle, bounded intake, source and confidentiality regressions."""
import copy,hashlib,io,json
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone
from docx import Document
from backend.apps.records.test_collection import WorkflowFixture
from backend.apps.records.models import RecordRevision,CourseStageDecision,DocumentIntake,DocumentIntakeCommit,RecordWorkspace,CourseExamination
from backend.apps.academics.models import CourseRecord,AcademicDataset
from backend.apps.organizations.models import Membership
from backend.apps.evidence.models import Evidence,EvidenceVersion
from backend.apps.records.document_intake import extract

class CourseLifecycleTests(WorkflowFixture):
    def create_course(self,workspace=None):
        from pathlib import Path
        payload=json.loads((Path(__file__).resolve().parents[3]/'sample-data/full-app-test.json').read_text())
        if not getattr(self,'_official_sources',None):
            catalog=self.source('course_catalog',{'edition':'2026','courses':[{'code':'SYN101','title':'Synthetic offering'}]},code='BASE-CAT')
            outcomes={row['po_code']:row['po_text'] for row in payload['clos'] if row.get('po_code')}
            program=self.source('program_specification',{'mission':'Synthetic mission','degree':'Synthetic degree','duration_years':4,'credit_hours':120,'academic_reference':'Synthetic reference','plos':[{'code':code,'text':text} for code,text in outcomes.items()]},code='BASE-PROG')
            self._official_sources={'catalog_revision':str(catalog.pk),'program_revision':str(program.pk)}
        scope=workspace or self.workspace
        payload['course_info'].update(course_name='Synthetic offering',course_code='SYN101',academic_year=scope.academic_year,semester=scope.semester.title())
        payload['sources']=copy.deepcopy(self._official_sources)
        result=self.client.post('/api/v1/courses/',{'workspace':str(scope.pk),'title':'Synthetic offering','course_code':'SYN101','payload':payload},format='json')
        self.assertEqual(result.status_code,201,result.data);return result.json()
    def path(self,row,action=''):return f'/api/v1/courses/{row["id"]}/'+action
    def post(self,row,action,body=None,person=None):
        if person:self.client.force_authenticate(person)
        return self.client.post(self.path(row,action+'/'),body or {},format='json',HTTP_IF_MATCH=str(row['revision']))
    def stage(self,row,stage='specification'):
        self.client.force_authenticate(self.author)
        if stage=='complete_file':
            # Build and independently review the actual required examinations;
            # the legacy generated blueprint is not an examination approval.
            categories={'midterm','final_written','final_practical','final_oral','practical','oral'}
            for activity in list(row['payload']['assessments']):
                if float(activity.get('percentage') or 0)<=0 or (activity.get('category') not in categories and activity.get('key') not in categories):continue
                existing=next((exam for exam in row['payload'].get('examinations',[]) if exam.get('assessment_key')==activity['key']),None)
                if existing:continue
                entry=self.exam(row);entry.update(id='required-'+activity['key'],assessment_key=activity['key'],title=activity.get('label') or activity['key'])
                entry['questions'][0]['marks']=activity.get('max_marks') or activity.get('marks')
                response=self.post(row,'examinations',{'examination':entry});self.assertEqual(response.status_code,200,response.data);row.clear();row.update(response.json())
                exam=CourseExamination.objects.get(course_id=row['id'],external_id=entry['id'])
                response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'submit'});self.assertEqual(response.status_code,200,response.data)
                response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'approve'},self.reviewer);self.assertEqual(response.status_code,200,response.data);self.client.force_authenticate(self.author)

        response=self.post(row,'stage-submit',{'stage':stage});self.assertEqual(response.status_code,200,response.data)
        self.client.force_authenticate(self.reviewer)
        response=self.post(row,'stage-review',{'stage':stage,'approved':True,'comment':'Synthetic independently verified.'});self.assertEqual(response.status_code,200,response.data)
        self.client.force_authenticate(self.author)
        return response.json()
    def source(self,kind,body,workspace=None,code=None):
        from django.contrib.auth import get_user_model
        if not getattr(self,'qa',None):
            self.qa=get_user_model().objects.create_user(username='synthetic-qa-administrator')
            Membership.objects.create(user=self.qa,faculty=self.faculty,program=self.program,role='program_admin')
        self.client.force_authenticate(self.qa)
        import uuid
        raw=b'SYNTHETIC OFFICIAL SOURCE ONLY'
        asset=Evidence.objects.create(workspace=workspace or self.workspace,title='Synthetic source document',code='source-'+uuid.uuid4().hex,created_by=self.author)
        version=EvidenceVersion.objects.create(evidence=asset,number=1,file=SimpleUploadedFile('source.txt',raw),original_name='source.txt',size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),scan_status='accepted',created_by=self.author)
        asset.current_version=version;asset.save()
        from .revisions import capture_revision
        capture_revision(asset,self.author)
        self.review('evidence',{'id':str(asset.pk),'revision':1})
        self.client.force_authenticate(self.qa)
        response=self.client.post('/api/v1/datasets/',{'workspace':str((workspace or self.workspace).pk),'kind':kind,'code':code or kind,'title':'Synthetic source','period':'2026','payload':{'source':'Synthetic official document','evidence_versions':[str(version.pk)],**body}},format='json')
        self.assertEqual(response.status_code,201,response.data)
        reviewed=self.review('datasets',response.json())
        return RecordRevision.objects.get(resource='datasets',record_id=reviewed['id'],number=reviewed['revision'])
    def exam(self,row,evidence=None):
        return {'id':'synthetic-exam','assessment_key':'midterm','title':'Synthetic midterm','date':'2026-11-01','duration_minutes':'60','policy_reference':'Synthetic approved exam policy','questions':[{'id':'q1','topic_id':row['payload']['schedule'][0]['id'],'clo_ids':[row['payload']['clos'][0]['id']],'identifier':'1','marks':'10','format':'MCQ','cognitive_level':'Apply'}],'evidence':evidence or []}
    def add_exam(self,row,evidence=None):
        response=self.post(row,'examinations',{'examination':self.exam(row,evidence)});self.assertEqual(response.status_code,200,response.data);return response.json()
    def test_independent_stage_return_approval_and_amendment(self):
        row=self.create_course();response=self.post(row,'stage-submit',{'stage':'specification'});self.assertEqual(response.status_code,200,response.data)
        response=self.post(row,'stage-review',{'stage':'specification','approved':False,'comment':''},self.reviewer);self.assertEqual(response.status_code,400)
        response=self.post(row,'stage-review',{'stage':'specification','approved':False,'comment':'Clarify the teaching plan.'});self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.json()['stages']['specification']['state'],'returned')
        self.stage(row)
        course=CourseRecord.objects.get(pk=row['id']);saved=copy.deepcopy(course.stage_decisions.filter(state='approved').first().snapshot)
        payload=copy.deepcopy(row['payload']);payload['course_report']['strengths']='Synthetic new results analysis'
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        workflow=self.client.get(self.path(row,'workflow/')).json();self.assertEqual(workflow['stages']['specification']['state'],'approved');self.assertEqual(workflow['stages']['complete_file']['state'],'draft')
        payload=response.json()['payload'];payload['resources']['main_reference']='A revised academic planning source'
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='2');self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(self.client.get(self.path(row,'workflow/')).json()['stages']['specification']['state'],'draft')
        self.assertEqual(course.stage_decisions.filter(state='approved').first().snapshot,saved)
    def test_complete_file_cannot_be_approved_using_specification_only_review(self):
        row=self.create_course();self.stage(row)
        self.assertEqual(self.post(row,'stage-review',{'stage':'complete_file','approved':True},self.reviewer).status_code,400)
        self.client.force_authenticate(self.author)
        self.study.refresh_from_db()
        response=self.client.post(f'/api/v1/studies/{self.study.pk}/records/',{'resource':'courses','record_id':row['id'],'revision':row['revision'],'course_stage':'complete_file'},format='json',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,400,response.data)
        with patch('backend.apps.records.exports.dispatch_export'):
            response=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'scope':'course','course_id':row['id'],'kind':'course-package','format':'zip','approved_only':True},format='json');self.assertEqual(response.status_code,400,response.data)
    def test_complete_file_freezes_revision_and_final_manifest(self):
        row=self.create_course();self.stage(row);self.stage(row,'complete_file')
        with patch('backend.apps.records.exports.dispatch_export'):
            response=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'scope':'course','course_id':row['id'],'kind':'course-package','format':'zip','approved_only':True},format='json')
        self.assertEqual(response.status_code,202,response.data)
        from backend.apps.publishing.models import ExportJob
        job=ExportJob.objects.get(pk=response.json()['id']);self.assertTrue(job.record_snapshot.approved);self.assertEqual(job.record_snapshot.payload['output_status'],'approved')
        self.study.refresh_from_db();response=self.client.post(f'/api/v1/studies/{self.study.pk}/records/',{'resource':'courses','record_id':row['id'],'revision':row['revision'],'course_stage':'complete_file'},format='json',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,201,response.data)
        target=self.study.courses.get();self.assertEqual(target.payload['_workflow_provenance']['stage'],'complete_file')
    def test_v2_requires_source_pins_before_submission_but_saves_draft(self):
        row=self.create_course();payload=copy.deepcopy(row['payload']);payload['version']='2';payload['sources']={}
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        response=self.post(response.json(),'stage-submit',{'stage':'specification'});self.assertEqual(response.status_code,400,response.data);self.assertIn('source_validation',str(response.data))
    def test_approved_catalog_pin_enforces_identity_and_exact_wording(self):
        row=self.create_course();source=self.source('course_catalog',{'edition':'2026-v1','courses':[{'code':'SYN101','title':'Synthetic offering'}]})
        payload=copy.deepcopy(row['payload']);payload['sources']={'catalog_revision':str(source.pk)}
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        response=self.client.patch(self.path(row),{'title':'Unapproved catalog wording'},format='json',HTTP_IF_MATCH='2');self.assertEqual(response.status_code,400,response.data)
        self.client.force_authenticate(self.outsider);self.assertEqual(self.client.get(f'/api/v1/record-workspaces/{self.workspace.pk}/course-sources/').status_code,404)
    def test_sources_reject_unreviewed_out_of_scope_and_expired_editions(self):
        row=self.create_course();source=self.source('course_catalog',{'edition':'expired','effective_until':'2025','courses':[{'code':'SYN101','title':'Synthetic offering'}]})
        payload=copy.deepcopy(row['payload']);payload['sources']={'catalog_revision':str(source.pk)}
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,400,response.data)
        response=self.client.get(f'/api/v1/record-workspaces/{self.workspace.pk}/course-sources/');self.assertEqual(response.status_code,200);self.assertNotIn(str(source.pk),[x['id'] for x in response.json()['catalogs']])
    def test_assignment_metadata_does_not_invalidate_academic_approval(self):
        row=self.create_course();self.stage(row)
        response=self.post(row,'assignment',{'assignment_revision':1,'reviewer':str(self.reviewer.pk)});self.assertEqual(response.status_code,403)
        Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='program_admin')
        response=self.post(row,'assignment',{'assignment_revision':1,'assigned_to':str(self.author.pk),'reviewer':str(self.reviewer.pk)});self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.json()['revision'],1);self.assertEqual(response.json()['stages']['specification']['state'],'approved')
        response=self.post(row,'assignment',{'assignment_revision':1,'reviewer':None});self.assertEqual(response.status_code,409)
        response=self.post(row,'assignment',{'assignment_revision':2,'reviewer':str(self.author.pk)});self.assertEqual(response.status_code,400)
    def test_examination_submission_review_and_marks_reconciliation(self):
        row=self.add_exam(self.create_course());exam=CourseExamination.objects.get(course_id=row['id'])
        response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'submit'});self.assertEqual(response.status_code,200,response.data)
        response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'approve'},self.reviewer);self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.json()['approved_revision'],1)
        self.client.force_authenticate(self.author);entry=self.exam(row);entry['questions'][0]['marks']='9'
        response=self.post(row,'examinations',{'examination':entry});self.assertEqual(response.status_code,200,response.data);row=response.json()
        response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'submit'});self.assertEqual(response.status_code,400,response.data)
    def test_confidential_exams_and_linked_files_are_hidden_from_viewer(self):
        row=self.create_course();asset,version=self.accepted_evidence();refs=[{'evidence_id':str(asset.pk),'version_id':str(version.pk),'name':'Private exam','mime':'application/octet-stream'}]
        row=self.add_exam(row,refs);self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get(self.path(row)).json()['payload']['examinations'],[])
        self.assertEqual(self.client.get(self.path(row,'examinations/')).json()['results'],[])
        self.assertEqual(self.client.get(self.path(row,'history/')).json()[0]['payload']['examinations'],[])
        self.assertEqual(self.client.get(f'/api/v1/evidence/{asset.pk}/download/?version={version.pk}').status_code,404)
    def test_examination_history_uses_offerings_and_preserves_gaps(self):
        row=self.create_course();spring=RecordWorkspace.objects.create(faculty=self.faculty,program=self.program,academic_year='2025',semester='spring',created_by=self.author);other=self.create_course(spring)
        response=self.client.get(self.path(row,'examination-history/?limit=3'));self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.json()['count'],1);self.assertTrue(response.json()['has_fewer_than_requested']);self.assertEqual(response.json()['offerings'][0]['course_id'],other['id'])
    def source_document(self):
        document=Document();document.add_paragraph('PLO1 Explain synthetic program fundamentals.');table=document.add_table(rows=1,cols=2);table.rows[0].cells[0].text='SYN101';table.rows[0].cells[1].text='Synthetic offering'
        raw=io.BytesIO();document.save(raw);content=raw.getvalue()
        asset=Evidence.objects.create(workspace=self.workspace,title='Synthetic document',code='DOC',created_by=self.author)
        version=EvidenceVersion.objects.create(evidence=asset,number=1,file=SimpleUploadedFile('synthetic.docx',content),original_name='synthetic.docx',size=len(content),sha256=hashlib.sha256(content).hexdigest(),scan_status='accepted',created_by=self.author)
        asset.current_version=version;asset.save();return asset,version
    def preview(self,kind='course_catalog'):
        if kind in ('course_catalog','program_specification'):Membership.objects.get_or_create(user=self.author,faculty=self.faculty,program=self.program,role='program_admin')
        _,version=self.source_document()
        with patch('backend.apps.records.tasks.dispatch_document_intake'):
            response=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-preview/',{'evidence_version':str(version.pk),'kind':kind},format='json')
        self.assertEqual(response.status_code,201,response.data);extract(response.json()['id']);return DocumentIntake.objects.get(pk=response.json()['id'])
    def test_local_document_intake_keeps_source_locations_and_requires_confirmation(self):
        item=self.preview();self.assertEqual(item.status,'ready',item.warnings);self.assertEqual(item.proposals['courses'][0]['code'],'SYN101');self.assertTrue(item.proposals['outcomes']);self.assertFalse(AcademicDataset.objects.exists())
        row={'kind':'course_catalog','code':'CAT','title':'Synthetic official catalog','period':'2026','payload':{'source':'Synthetic source','edition':'2026','courses':[{'code':'SYN101','title':'Synthetic offering'}]}}
        body={'preview_id':str(item.pk),'rows':[row],'confirmed_source_hash':item.source_hash}
        response=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-commit/',body,format='json');self.assertEqual(response.status_code,201,response.data)
        again=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-commit/',body,format='json');self.assertEqual(again.status_code,201);self.assertEqual(again.json()['receipt'],response.json()['receipt']);self.assertEqual(AcademicDataset.objects.count(),1);self.assertIsNone(AcademicDataset.objects.get().approved_revision)
    def test_intake_rejects_bad_source_expiry_scan_and_other_preview_author(self):
        item=self.preview();body={'preview_id':str(item.pk),'rows':[],'confirmed_source_hash':'0'*64}
        response=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-commit/',body,format='json');self.assertEqual(response.status_code,400)
        self.client.force_authenticate(self.reviewer);response=self.client.get(f'/api/v1/record-workspaces/{self.workspace.pk}/document-preview/?preview_id={item.pk}');self.assertEqual(response.status_code,403)
        self.client.force_authenticate(self.author);item.expires_at=timezone.now();item.save();response=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-commit/',body,format='json');self.assertEqual(response.status_code,400)
    def test_malformed_document_fails_to_manual_without_mutating_course(self):
        item=self.preview('course_specification');DocumentIntake.objects.filter(pk=item.pk).update(status='queued',attempts=0)
        with patch('backend.apps.records.document_intake.subprocess.run',side_effect=TimeoutError('bounded timeout')):extract(item.pk)
        item.refresh_from_db();self.assertEqual(item.status,'needs_manual');self.assertFalse(CourseRecord.objects.exists());self.assertFalse(item.committed_records)
    def test_migration_report_is_read_only_and_does_not_invent_approval(self):
        row=self.create_course();before=copy.deepcopy(CourseRecord.objects.get(pk=row['id']).payload);out=io.StringIO();call_command('audit_course_migration',stdout=out)
        report=json.loads(out.getvalue());self.assertTrue(report['read_only']);self.assertEqual(report['record_count'],1);self.assertEqual(report['records'][0]['payload_version'],'1');self.assertEqual(CourseRecord.objects.get(pk=row['id']).payload,before);self.assertFalse(CourseStageDecision.objects.exists())

    def test_pinned_program_links_preserve_official_wording_and_multi_mapping(self):
        row=self.create_course()
        program=self.source('program_specification',{'mission':'Synthetic mission','degree':'Synthetic degree','duration_years':4,'credit_hours':120,'academic_reference':'Synthetic reference','plos':[{'code':'P1','text':'Official first outcome'},{'code':'P2','text':'Official second outcome'}]})
        payload=copy.deepcopy(row['payload']);payload['sources']={'program_revision':str(program.pk)}
        for clo in payload['clos']:clo.update(po_code='',po_text='',plo_links=[])
        payload['clos'][0].update(po_code='P1',po_text='Official first outcome',plo_links=[{'code':'P2','text':'Official second outcome','source_revision':str(program.pk)}])
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        payload=response.json()['payload'];payload['clos'][0]['plo_links'][0]['text']='Unapproved wording injection'
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='2');self.assertEqual(response.status_code,400,response.data)
        aligned=self.client.get(self.path(row,'alignment/')).json();self.assertEqual(len(aligned['clo_plo'][0]['plos']),2);self.assertIn('not evidence',aligned['interpretation'])
    def test_pinned_policy_cannot_be_overridden_by_author(self):
        row=self.create_course();policy=self.source('course_policy',{'edition':'2026','reference':'Synthetic policy','profile':'flexible','week_count':15,'cognitive_levels':['Remember','Apply'],'assessment_groups':[],'required_evidence':[]})
        payload=copy.deepcopy(row['payload']);payload['sources']={'policy_revision':str(policy.pk)};payload['policy']=copy.deepcopy(policy.payload['payload'])
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        payload=response.json()['payload'];payload['policy']['week_count']=4
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='2');self.assertEqual(response.status_code,400,response.data)
    def test_stale_extraction_commit_cannot_overwrite_course(self):
        row=self.create_course();item=self.preview('course_specification')
        body={'preview_id':str(item.pk),'confirmed_source_hash':item.source_hash,'course_id':row['id'],'expected_revision':0,'payload':row['payload']}
        response=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-commit/',body,format='json');self.assertEqual(response.status_code,409,response.data)
        self.assertEqual(CourseRecord.objects.get(pk=row['id']).revision,1);self.assertFalse(DocumentIntakeCommit.objects.exists())
    def test_package_includes_exam_evidence_and_pending_scan_blocks_export(self):
        row=self.create_course();asset,version=self.accepted_evidence();refs=[{'evidence_id':str(asset.pk),'version_id':str(version.pk),'name':'Synthetic exam','mime':'text/plain'}];row=self.add_exam(row,refs)
        request={'workspace_id':str(self.workspace.pk),'scope':'course','course_id':row['id'],'kind':'course-package','format':'zip','approved_only':False}
        with patch('backend.apps.records.exports.dispatch_export'):
            result=self.client.post('/api/v1/exports/',request,format='json')
        self.assertEqual(result.status_code,202,result.data)
        from backend.apps.publishing.models import ExportJob
        job=ExportJob.objects.get(pk=result.json()['id']);self.assertEqual(job.record_snapshot.payload['evidence'][0]['versions'][0]['id'],str(version.pk))
        version.scan_status='pending';version.save(update_fields=['scan_status']);result=self.client.post('/api/v1/exports/',request,format='json');self.assertEqual(result.status_code,400,result.data)
    def test_source_and_examination_references_survive_backup_without_destination_approval(self):
        from backend.apps.studies.services import snapshot_payload
        from backend.apps.publishing.backup import restore_backup
        from rest_framework.test import APIRequestFactory,force_authenticate
        from rest_framework.request import Request
        row=self.create_course();catalog=self.source('course_catalog',{'edition':'2026','courses':[{'code':'SYN101','title':'Synthetic offering'}]})
        source_version=EvidenceVersion.objects.get(pk=catalog.payload['payload']['evidence_versions'][0]);self.review('evidence',{'id':str(source_version.evidence_id),'revision':1})
        payload=copy.deepcopy(row['payload']);payload['sources']={**self._official_sources,'catalog_revision':str(catalog.pk)}
        changed=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(changed.status_code,200,changed.data);row=changed.json()
        refs=[{'evidence_id':str(source_version.evidence_id),'version_id':str(source_version.pk),'name':'Synthetic source','mime':'text/plain'}]
        row=self.add_exam(row,refs);self.stage(row)
        # Selecting specification evidence retains exact source editions but does not grant complete-file approval.
        selected=self.select('courses',{'id':row['id'],'revision':row['revision']});self.assertEqual(selected.status_code,201,selected.data)
        target=self.study.courses.get();self.assertTrue(target.payload['_source_editions']);self.assertNotEqual(target.payload['examinations'][0]['evidence'][0]['version_id'],str(source_version.pk))
        # Full ZIP backup uses the existing immutable study envelope.
        from backend.apps.studies.services import build_snapshot
        from backend.apps.publishing.models import ExportJob
        from backend.apps.publishing.tasks import build_artifact
        snapshot=build_snapshot(self.study,self.author)
        job=ExportJob.objects.create(study=self.study,snapshot=snapshot,scope='study',kind='study-backup',format='zip',created_by=self.author)
        raw,_,_=build_artifact(job)
        request=APIRequestFactory().post('/');force_authenticate(request,self.author);request=Request(request)
        with patch('backend.apps.publishing.tasks.scan_restored_evidence.apply_async'):
            restored,receipt,queued=restore_backup(SimpleUploadedFile('synthetic.zip',raw),{'title':'Restored synthetic','faculty':str(self.faculty.pk),'program':str(self.program.pk),'academic_year':'2026','cycle':'restored'},request)
        course=restored.courses.get();self.assertEqual(course.payload['sources'],{});self.assertIn('_restored_source_provenance',course.payload);self.assertNotIn('_workflow_provenance',course.payload);self.assertIsNone(course.approved_revision)
        restored_version=course.payload['examinations'][0]['evidence'][0]['version_id'];self.assertTrue(restored.evidence.filter(versions__pk=restored_version).exists());self.assertNotEqual(restored_version,target.payload['examinations'][0]['evidence'][0]['version_id'])

    def test_full_v2_source_exam_final_package_and_amendment_journey(self):
        from backend.tests.test_course_v2_documents import payload as v2_payload
        row=self.create_course()
        policy=self.source('course_policy',{'edition':'2026','reference':'SYNTHETIC POLICY','profile':'flexible','week_count':15,'cognitive_levels':['Apply'],'assessment_groups':[],'required_evidence':[]})
        payload=v2_payload();payload['course_info']=copy.deepcopy(row['payload']['course_info']);payload['sources']={**self._official_sources,'policy_revision':str(policy.pk)};payload['policy']=copy.deepcopy(policy.payload['payload'])
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data);row=response.json()
        self.stage(row)
        exam=CourseExamination.objects.get(course_id=row['id']);response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'submit'});self.assertEqual(response.status_code,200,response.data)
        response=self.post(row,'examination-review',{'examination_id':str(exam.pk),'operation':'approve'},self.reviewer);self.assertEqual(response.status_code,200,response.data)
        self.stage(row,'complete_file')
        with patch('backend.apps.records.exports.dispatch_export'):
            response=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'scope':'course','course_id':row['id'],'kind':'course-package','format':'zip','approved_only':True},format='json')
        self.assertEqual(response.status_code,202,response.data)
        from backend.apps.publishing.models import ExportJob
        frozen=ExportJob.objects.get(pk=response.json()['id']).record_snapshot;before=copy.deepcopy(frozen.payload)
        payload=copy.deepcopy(row['payload']);payload['course_report']['strengths']='A later verified observation.'
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH=str(row['revision']));self.assertEqual(response.status_code,200,response.data)
        workflow=self.client.get(self.path(row,'workflow/')).json();self.assertEqual(workflow['stages']['specification']['state'],'approved');self.assertEqual(workflow['stages']['complete_file']['state'],'draft');frozen.refresh_from_db();self.assertEqual(frozen.payload,before)

    def test_confidential_export_download_and_study_snapshots_are_not_viewer_backdoors(self):
        row=self.create_course();asset,version=self.accepted_evidence();self.review('evidence',{'id':str(asset.pk),'revision':1})
        row=self.add_exam(row,[{'evidence_id':str(asset.pk),'version_id':str(version.pk),'name':'Synthetic confidential examination','mime':'text/plain'}]);self.stage(row)
        # Catalog/program source documents must also be reviewed before they can enter a study.
        for key in self._official_sources.values():
            source=RecordRevision.objects.get(pk=key);source_version=EvidenceVersion.objects.get(pk=source.payload['payload']['evidence_versions'][0]);self.review('evidence',{'id':str(source_version.evidence_id),'revision':1})
        selected=self.select('courses',{'id':row['id'],'revision':row['revision']});self.assertEqual(selected.status_code,201,selected.data)
        target=self.study.courses.get()
        with patch('backend.apps.records.exports.dispatch_export'):
            response=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'scope':'course','course_id':row['id'],'kind':'course-package','format':'zip','approved_only':False},format='json');self.assertEqual(response.status_code,202,response.data)
        export_id=response.json()['id'];self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get(f'/api/v1/exports/{export_id}/').status_code,404)
        self.assertEqual(self.client.get(self.path({'id':str(target.pk)})).json()['payload']['examinations'],[])
        snapshot=self.client.get(f'/api/v1/studies/{self.study.pk}/snapshot/').json();self.assertEqual(snapshot['courses'][0]['payload']['examinations'],[])
        selected_version=target.payload['examinations'][0]['evidence'][0]['version_id'];selected_asset=EvidenceVersion.objects.get(pk=selected_version).evidence_id
        self.assertEqual(self.client.get(f'/api/v1/evidence/{selected_asset}/download/?version={selected_version}').status_code,404)

    def test_readiness_returns_actionable_fields_and_grade_intake_preserves_specification(self):
        row=self.create_course();self.stage(row)
        payload=copy.deepcopy(row['payload']);payload['_intake_sources']=[{'kind':'grades','preview':'synthetic-grade-preview','version_id':'synthetic-provenance'}]
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        workflow=self.client.get(self.path(row,'workflow/')).json();self.assertEqual(workflow['stages']['specification']['state'],'approved')
        payload=response.json()['payload'];payload['course_info']['coordinator_name']=''
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='2');self.assertEqual(response.status_code,200,response.data)
        result=self.post(response.json(),'validate',{'milestone':'specification'});self.assertEqual(result.status_code,200,result.data)
        self.assertFalse(result.json()['ready']);self.assertTrue(any(item['field_path'].startswith('course_info') for item in result.json()['issues']));self.assertTrue(all(not item['message'].startswith('{') for item in result.json()['issues']))
    def test_stage_notifications_and_course_deadline_reminders_are_deduplicated(self):
        from datetime import timedelta
        from backend.apps.identity.models import Notification
        from backend.apps.identity.notifications import generate_deadline_reminders,reminder_is_current
        from backend.apps.records.models import CourseWorkflow
        row=self.create_course();course=CourseRecord.objects.get(pk=row['id'])
        task=CourseWorkflow.objects.create(course=course,reviewer=self.reviewer,due_at=timezone.now()+timedelta(days=1))
        self.post(row,'stage-submit',{'stage':'specification'});count=Notification.objects.filter(recipient=self.reviewer,kind='review_requested',params__title=row['title']).count();self.assertEqual(count,1)
        self.post(row,'stage-submit',{'stage':'specification'});self.assertEqual(Notification.objects.filter(recipient=self.reviewer,kind='review_requested',params__title=row['title']).count(),count)
        self.assertEqual(generate_deadline_reminders(),1);self.assertEqual(generate_deadline_reminders(),0)
        reminder=Notification.objects.get(recipient=self.author,kind='due_soon');self.assertEqual(reminder.params['resource'],'course_workflow');self.assertEqual(reminder.action_url,f'/records/courses?workspace={self.workspace.pk}')
        task.due_at=timezone.now()+timedelta(days=20);task.save()
        from backend.apps.identity.models import NotificationPreference
        preference=NotificationPreference.objects.get(user=self.author);self.assertFalse(reminder_is_current(reminder,preference))
    def test_only_qa_administrators_can_register_catalogs_and_policies(self):
        response=self.client.post('/api/v1/datasets/',{'workspace':str(self.workspace.pk),'kind':'course_catalog','code':'FORBIDDEN','title':'Synthetic','period':'2026','payload':{'source':'Synthetic','edition':'2026','courses':[{'code':'SYN101','title':'Synthetic offering'}]}},format='json');self.assertEqual(response.status_code,400,response.data)
        source=self.client.get(f'/api/v1/record-workspaces/{self.workspace.pk}/course-sources/').json();self.assertFalse(source['can_manage_sources'])
    def test_course_improvement_references_reject_other_workspace_and_preserve_selected_tasks(self):
        from backend.apps.improvement.models import ImprovementAction
        row=self.create_course();other=RecordWorkspace.objects.create(faculty=self.faculty,program=self.other,academic_year='2026',semester='fall',created_by=self.outsider)
        task=ImprovementAction.objects.create(workspace=other,title='Other program task',created_by=self.outsider)
        payload=copy.deepcopy(row['payload']);payload['course_report']['improvement_action_ids']=[str(task.pk)]
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,400,response.data)

    def test_course_specification_extraction_distinguishes_clos_from_program_columns(self):
        from backend.apps.records.document_parser import parse
        from backend.generators import course_spec
        from backend.models.course_data import FullCourseData
        from backend.tests.test_course_v2_documents import payload as v2_payload
        import tempfile
        from pathlib import Path
        source=v2_payload();source['clos'][0]['clo_text']='A unique synthetic course outcome distinct from the program outcome.'
        raw=course_spec.generate(FullCourseData.model_validate(source))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'synthetic.docx';path.write_bytes(raw);result=parse(path,'.docx')
        self.assertEqual(result['clos'][0]['code'],'CLO1');self.assertEqual(result['clos'][0]['text'],source['clos'][0]['clo_text']);self.assertNotIn(result['clos'][0]['po_text'],result['clos'][0]['text']);self.assertEqual(result['clos'][0]['location']['table'],2)

    def test_complete_file_requires_separate_reviewed_examinations_for_weighted_exam_activities(self):
        row=self.create_course();self.stage(row)
        response=self.post(row,'stage-submit',{'stage':'complete_file'});self.assertEqual(response.status_code,400,response.data);self.assertIn('missing_examination',str(response.data));self.assertFalse(CourseStageDecision.objects.filter(course_id=row['id'],stage='complete_file').exists())
    def test_course_specification_intake_never_reuses_ids_for_changed_meanings(self):
        row=self.create_course();item=self.preview('course_specification');payload=copy.deepcopy(row['payload']);old_id=payload['clos'][0]['id'];payload['clos'][0]['clo_text']='A new independently verifiable course outcome meaning.'
        response=self.client.post(f'/api/v1/record-workspaces/{self.workspace.pk}/document-commit/',{'preview_id':str(item.pk),'confirmed_source_hash':item.source_hash,'course_id':row['id'],'expected_revision':row['revision'],'payload':payload},format='json');self.assertEqual(response.status_code,201,response.data)
        course=CourseRecord.objects.get(pk=row['id']);self.assertNotEqual(course.payload['clos'][0]['id'],old_id);self.assertEqual(course.payload['clos'][1]['id'],row['payload']['clos'][1]['id'])

    def test_former_contributor_is_not_an_eligible_independent_reviewer(self):
        row=self.create_course()
        from django.contrib.auth import get_user_model
        contributor=get_user_model().objects.create_user(username='synthetic-former-contributor')
        Membership.objects.create(user=contributor,faculty=self.faculty,program=self.program,role='author')
        Membership.objects.create(user=contributor,faculty=self.faculty,program=self.program,role='reviewer')
        from backend.apps.academics.models import CourseRecord
        CourseRecord.objects.filter(pk=row['id']).update(assigned_to=contributor)
        self.client.force_authenticate(contributor);response=self.client.patch(self.path(row),{'title':'Synthetic offering'},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data);row=response.json()
        CourseRecord.objects.filter(pk=row['id']).update(assigned_to=self.author)
        self.client.force_authenticate(self.qa)
        workflow=self.client.get(self.path(row,'workflow/')).json();person=next(x for x in workflow['eligible_people'] if x['id']==str(contributor.pk));self.assertFalse(person['approve']);self.assertTrue(person['write'])
        result=self.post(row,'assignment',{'assignment_revision':1,'reviewer':str(contributor.pk)});self.assertEqual(result.status_code,400,result.data)
    def test_workspace_resolve_treats_equivalent_academic_year_formats_as_one_offering_scope(self):
        existing=RecordWorkspace.objects.create(faculty=self.faculty,program=self.program,academic_year='2026/2027',semester='spring',created_by=self.author)
        response=self.client.post('/api/v1/record-workspaces/resolve/',{'faculty':str(self.faculty.pk),'program':str(self.program.pk),'academic_year':'2026–2027','semester':'spring'},format='json');self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.json()['id'],str(existing.pk))

    def test_examination_confidentiality_cannot_be_released_by_false_like_non_boolean_values(self):
        row=self.create_course();entry=self.exam(row)
        for value in (0,'',None,'false',False):
            entry['confidential']=value
            result=self.post(row,'examinations',{'examination':entry});self.assertEqual(result.status_code,400,result.data)
        self.assertFalse(CourseExamination.objects.filter(course_id=row['id']).exists())

    def test_semester_schedule_operational_room_change_preserves_specification_approval(self):
        row=self.create_course();self.stage(row)
        payload=copy.deepcopy(row['payload']);payload['timetable']=[{'id':'meeting-1','day':'Monday','start_time':'10:00','end_time':'11:00','room':'Synthetic room B','section':'1','instructor':'Synthetic teacher'}]
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data)
        workflow=self.client.get(self.path(row,'workflow/')).json();self.assertEqual(workflow['stages']['specification']['state'],'approved');self.assertEqual(workflow['stages']['complete_file']['state'],'draft')

    def test_faculty_official_catalog_delegates_only_declared_source_versions_to_program_study(self):
        from backend.apps.records.models import RecordReview
        from backend.apps.records.revisions import capture_revision
        row=self.create_course()
        faculty_workspace=RecordWorkspace.objects.create(faculty=self.faculty,program=None,academic_year='2026',semester='year',created_by=self.qa)
        Membership.objects.create(user=self.qa,faculty=self.faculty,program=None,role='faculty_admin')
        Membership.objects.create(user=self.reviewer,faculty=self.faculty,program=None,role='reviewer')
        asset=Evidence.objects.create(workspace=faculty_workspace,title='Synthetic official catalog source',code='FACULTY-CATALOG',created_by=self.qa)
        versions=[]
        for number,raw in enumerate((b'SYNTHETIC OFFICIAL CATALOG SOURCE ONLY',b'SYNTHETIC UNRELATED PRIVATE FACULTY DATA'),1):
            versions.append(EvidenceVersion.objects.create(evidence=asset,number=number,file=SimpleUploadedFile(f'version-{number}.txt',raw),original_name=f'version-{number}.txt',size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),scan_status='accepted',created_by=self.qa))
        asset.current_version=versions[1];asset.save()
        envelope=capture_revision(asset,self.qa);RecordReview.objects.create(revision=envelope,approved=True,created_by=self.reviewer)
        catalog=AcademicDataset.objects.create(workspace=faculty_workspace,kind='course_catalog',code='FAC-CAT',title='Faculty-wide synthetic catalog',period='2026',created_by=self.qa,payload={'source':'Synthetic official source','evidence_versions':[str(versions[0].pk)],'edition':'2026','courses':[{'code':'SYN101','title':'Synthetic offering'}]})
        source=capture_revision(catalog,self.qa);RecordReview.objects.create(revision=source,approved=True,created_by=self.reviewer)
        payload=copy.deepcopy(row['payload']);payload['sources']['catalog_revision']=str(source.pk)
        response=self.client.patch(self.path(row),{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data);row=response.json()
        self.stage(row);self.stage(row,'complete_file')
        self.study.refresh_from_db();response=self.client.post(f'/api/v1/studies/{self.study.pk}/records/',{'resource':'courses','record_id':row['id'],'revision':row['revision'],'course_stage':'complete_file'},format='json',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,201,response.data)
        target=self.study.courses.get();selected=target.payload['_source_editions']['catalog_revision']['payload']['evidence_versions'];self.assertEqual(len(selected),1)
        selected_version=EvidenceVersion.objects.get(pk=selected[0]);self.assertEqual(selected_version.sha256,versions[0].sha256);self.assertNotEqual(selected_version.sha256,versions[1].sha256);self.assertEqual(selected_version.evidence.versions.count(),1)
        self.assertEqual(self.client.get(f'/api/v1/evidence/{asset.pk}/').status_code,404)
        self.assertEqual(self.client.get(f'/api/v1/record-workspaces/{faculty_workspace.pk}/').status_code,404)
        financial=AcademicDataset.objects.create(workspace=faculty_workspace,kind='resources',code='PRIVATE-FACULTY-DATA',title='Unrelated private source',period='2026',created_by=self.qa,payload={'source':'Synthetic private data','evidence_versions':[str(versions[1].pk)]})
        financial_source=capture_revision(financial,self.qa);RecordReview.objects.create(revision=financial_source,approved=True,created_by=self.reviewer)
        self.study.refresh_from_db();response=self.client.post(f'/api/v1/studies/{self.study.pk}/records/',{'resource':'datasets','record_id':str(financial.pk),'revision':1},format='json',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,403,response.data)

    def test_course_list_summary_exposes_scoped_review_assignments_and_stage_submissions(self):
        from backend.apps.records.models import CourseWorkflow
        row=self.create_course();course=CourseRecord.objects.get(pk=row['id'])
        CourseWorkflow.objects.create(course=course,reviewer=self.reviewer)
        result=self.post(row,'stage-submit',{'stage':'specification'});self.assertEqual(result.status_code,200,result.data)
        self.client.force_authenticate(self.reviewer)
        rows=self.client.get('/api/v1/courses/?mine=true').json();listed=next(item for item in rows if item['id']==row['id'])
        self.assertEqual(listed['workflow_summary']['reviewer'],str(self.reviewer.pk));self.assertEqual(listed['workflow_summary']['specification_state'],'submitted');self.assertEqual(listed['workflow_summary']['complete_file_state'],'draft')
        self.assertEqual(listed['workspace_context']['academic_year'],self.workspace.academic_year);self.assertEqual(listed['workspace_context']['program_name'],self.program.name);self.assertNotIn('snapshot',listed['workflow_summary'])
        self.client.force_authenticate(self.outsider);self.assertEqual(self.client.get('/api/v1/courses/?mine=true').json(),[])
    def test_unassigned_independent_reviewer_can_find_new_stage_submissions_in_my_work(self):
        row=self.create_course();self.post(row,'stage-submit',{'stage':'specification'})
        self.client.force_authenticate(self.reviewer)
        rows=self.client.get('/api/v1/courses/?mine=true').json();self.assertEqual([row['id']],[item['id'] for item in rows])
        self.assertEqual(rows[0]['workflow_summary']['specification_state'],'submitted')
