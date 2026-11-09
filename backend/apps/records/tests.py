"""Synthetic end-to-end regression cases for independent records and study pins."""
import hashlib,io,json,tempfile
from pathlib import Path
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase,override_settings
from rest_framework.test import APIClient
from backend.apps.organizations.models import Faculty,Program,Membership
from backend.apps.frameworks.models import FrameworkVersion,SourceDocument,TemplateVersion
from backend.apps.studies.models import Study
from backend.apps.studies.services import build_snapshot
from backend.apps.academics.models import CourseRecord,AcademicDataset
from backend.apps.evidence.models import Evidence,EvidenceVersion
from backend.apps.records.models import RecordWorkspace,RecordRevision,RecordReview,StudyRecordLink,LegacyRecordImport
from backend.apps.records.revisions import capture_revision
from backend.apps.publishing.models import ExportJob
from backend.apps.publishing.tasks import build_artifact

class IndependentRecordTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User=get_user_model()
        cls.author=User.objects.create_user(username='record-author',password='test-only-password')
        cls.reviewer=User.objects.create_user(username='record-reviewer',password='test-only-password')
        cls.viewer=User.objects.create_user(username='record-viewer',password='test-only-password')
        cls.outsider=User.objects.create_user(username='record-outsider',password='test-only-password')
        cls.faculty=Faculty.objects.create(name='Synthetic faculty',code='SYN')
        cls.program=Program.objects.create(faculty=cls.faculty,name='Synthetic program',code='SP')
        cls.other=Program.objects.create(faculty=cls.faculty,name='Other program',code='OP')
        for user,role,program in [(cls.author,'author',cls.program),(cls.reviewer,'reviewer',cls.program),(cls.viewer,'viewer',cls.program),(cls.outsider,'author',cls.other)]:Membership.objects.create(user=user,faculty=cls.faculty,program=program,role=role)
        cls.workspace=RecordWorkspace.objects.create(faculty=cls.faculty,program=cls.program,academic_year='2026',semester='fall',created_by=cls.author)
        cls.framework=FrameworkVersion.objects.create(key='test',type='program',version='2025',title='Synthetic framework',source_hash='0'*64,catalog={'id':'test','version':'2025','type':'program','standards':[{'id':'S1','code':'1','indicators':[{'id':'I1','code':'1.1','requirements':[]}]}]})
        cls.study=Study.objects.create(title='Synthetic study',faculty=cls.faculty,program=cls.program,academic_year='2026',cycle='test',framework=cls.framework,created_by=cls.author)
    def setUp(self):
        self.client=APIClient();self.client.force_authenticate(self.author)
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        override=override_settings(MEDIA_ROOT=tmp.name);override.enable();self.addCleanup(override.disable)
    def create_course(self,workspace=None):
        payload=json.loads((Path(__file__).resolve().parents[3]/'sample-data/full-app-test.json').read_text())
        scope=workspace or self.workspace
        payload['course_info'].update(course_name='Synthetic offering',course_code='SYN101',academic_year=scope.academic_year,semester=scope.semester.title())
        result=self.client.post('/api/v1/courses/',{'workspace':str((workspace or self.workspace).pk),'title':'Synthetic offering','course_code':'SYN101','payload':payload},format='json')
        self.assertEqual(result.status_code,201,result.data)
        return result.json()
    def review(self,resource,row):
        self.client.force_authenticate(self.author)
        response=self.client.post(f'/api/v1/{resource}/{row["id"]}/submit-record/',{},HTTP_IF_MATCH=str(row['revision']))
        self.assertEqual(response.status_code,200,response.data)
        self.client.force_authenticate(self.reviewer)
        response=self.client.post(f'/api/v1/{resource}/{row["id"]}/review-record/',{},HTTP_IF_MATCH=str(row['revision']))
        self.assertEqual(response.status_code,200,response.data)
        self.client.force_authenticate(self.author)
        return response.json()
    def select(self,resource,row,replace=False):
        self.study.refresh_from_db()
        return self.client.post(f'/api/v1/studies/{self.study.pk}/records/',{'resource':resource,'record_id':row['id'],'revision':row['revision'],'replace':replace},format='json',HTTP_IF_MATCH=str(self.study.revision))
    def accepted_evidence(self,workspace=None):
        obj=Evidence.objects.create(workspace=workspace or self.workspace,title='Synthetic evidence',code='EV1',created_by=self.author)
        raw=b'SYNTHETIC TEST ONLY'
        version=EvidenceVersion.objects.create(evidence=obj,number=1,file=SimpleUploadedFile('test.txt',raw),original_name='test.txt',size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),scan_status='accepted',created_by=self.author)
        obj.current_version=version;obj.save();capture_revision(obj,self.author)
        return obj,version
    def test_create_course_without_study_and_separate_semester_offerings(self):
        row=self.create_course();self.assertIsNone(row['study']);self.assertEqual(row['workspace'],str(self.workspace.pk));self.assertEqual(Study.objects.count(),1)
        spring=RecordWorkspace.objects.create(faculty=self.faculty,program=self.program,academic_year='2026',semester='spring',created_by=self.author)
        other=self.create_course(spring)
        self.assertNotEqual(row['id'],other['id']);self.assertEqual(row['definition'],other['definition'])
    def test_workspace_resolve_is_idempotent_and_does_not_create_studies(self):
        data={'faculty':str(self.faculty.pk),'program':str(self.program.pk),'academic_year':'2026','semester':'fall'}
        response=self.client.post('/api/v1/record-workspaces/resolve/',data,format='json');self.assertEqual(response.status_code,200,response.data);self.assertEqual(response.json()['id'],str(self.workspace.pk));self.assertEqual(Study.objects.count(),1)
    def test_cross_program_and_viewer_access_is_denied(self):
        row=self.create_course();self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f'/api/v1/courses/{row["id"]}/').status_code,404)
        self.assertEqual(self.client.get('/api/v1/courses/').json(),[])
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'Forbidden'},HTTP_IF_MATCH='1').status_code,403)
    def test_dual_owner_and_ownership_changes_are_rejected(self):
        row=self.create_course()
        result=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'study':str(self.study.pk)},HTTP_IF_MATCH='1')
        self.assertEqual(result.status_code,400)
    def test_review_is_independent_and_edits_clear_submission_and_approval(self):
        row=self.create_course()
        self.assertEqual(self.client.post(f'/api/v1/courses/{row["id"]}/review-record/',{},HTTP_IF_MATCH='1').status_code,403)
        self.review('courses',row)
        changed=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'Changed offering'},HTTP_IF_MATCH='1')
        self.assertEqual(changed.status_code,200,changed.data);self.assertIsNone(changed.json()['approved_revision']);self.assertIsNone(changed.json()['submitted_revision'])
        self.assertEqual(RecordReview.objects.count(),1)
    def test_author_with_reviewer_membership_cannot_review_own_record(self):
        Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='reviewer')
        row=self.create_course();self.client.post(f'/api/v1/courses/{row["id"]}/submit-record/',{},HTTP_IF_MATCH='1')
        self.assertEqual(self.client.post(f'/api/v1/courses/{row["id"]}/review-record/',{},HTTP_IF_MATCH='1').status_code,400)
    def test_unreviewed_source_cannot_be_selected(self):
        row=self.create_course();self.assertEqual(self.select('courses',row).status_code,400);self.assertFalse(self.study.courses.exists())
    def test_study_selection_pins_reviewed_version_and_requires_explicit_update(self):
        row=self.review('courses',self.create_course());selected=self.select('courses',row);self.assertEqual(selected.status_code,201,selected.data)
        target=self.study.courses.get();snapshot=build_snapshot(self.study,self.author);frozen=json.dumps(snapshot.payload,sort_keys=True)
        changed=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'New semester finding'},HTTP_IF_MATCH='1');self.assertEqual(changed.status_code,200,changed.data)
        self.assertEqual(changed.json()['reviewed_source'],{'revision':1,'title':'Synthetic offering'})
        target.refresh_from_db();self.assertEqual(target.title,'Synthetic offering');snapshot.refresh_from_db();self.assertEqual(json.dumps(snapshot.payload,sort_keys=True),frozen)
        updated=self.review('courses',changed.json());self.assertEqual(self.select('courses',updated).status_code,400)
        self.assertEqual(self.select('courses',updated,replace=True).status_code,201)
        target.refresh_from_db();self.assertEqual(target.title,'New semester finding');self.assertEqual(target.revision,2)
        self.assertEqual(self.client.patch(f'/api/v1/courses/{target.pk}/',{'title':'Bypass'},HTTP_IF_MATCH='2').status_code,400)
    def test_selected_course_keeps_reviewed_evidence_and_remaps_ids(self):
        asset,version=self.accepted_evidence();self.review('evidence',{'id':str(asset.pk),'revision':1})
        row=self.create_course();payload=row['payload'];payload['_supporting_evidence']={'curriculum_vitae':[{'evidence_id':str(asset.pk),'version_id':str(version.pk),'name':'test.txt','mime':'text/plain'}]}
        changed=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(changed.status_code,200,changed.data)
        row=self.review('courses',changed.json());result=self.select('courses',row);self.assertEqual(result.status_code,201,result.data)
        target=self.study.courses.get();ref=target.payload['_supporting_evidence']['curriculum_vitae'][0];copy=EvidenceVersion.objects.get(pk=ref['version_id'])
        self.assertNotEqual(str(copy.pk),str(version.pk));self.assertEqual(copy.evidence.study_id,self.study.pk);self.assertEqual(copy.file.name,version.file.name);self.assertEqual(copy.sha256,version.sha256)
    def test_academic_profile_can_be_created_and_reviewed_without_study(self):
        result=self.client.post('/api/v1/datasets/',{'workspace':str(self.workspace.pk),'kind':'profile','code':'PROFILE','title':'Synthetic profile','period':'2026','payload':{'source':'Synthetic source','mission':'Synthetic mission'}},format='json')
        self.assertEqual(result.status_code,201,result.data);row=self.review('datasets',result.json());selected=self.select('datasets',row);self.assertEqual(selected.status_code,201,selected.data)
        self.assertEqual(self.study.datasets.get().approved_revision,1)
    def test_record_export_uses_private_workspace_snapshot_and_scope_acl(self):
        row=self.create_course()
        with patch('backend.apps.publishing.tasks.dispatch_export'):
            result=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'course_id':row['id'],'scope':'course','kind':'course-spec','format':'docx'},format='json')
        self.assertEqual(result.status_code,202,result.data);job=ExportJob.objects.get(pk=result.json()['id']);self.assertIsNone(job.study_id);self.assertIsNotNone(job.record_snapshot_id)
        content,manifest,kind=build_artifact(job);self.assertTrue(content.startswith(b'PK'));self.assertEqual(kind,'docx');self.assertFalse(manifest['approved'])
        self.client.force_authenticate(self.outsider);self.assertEqual(self.client.get(f'/api/v1/exports/{job.pk}/').status_code,404)
    def test_legacy_promotion_is_idempotent_and_does_not_mutate_snapshot(self):
        payload=json.loads((Path(__file__).resolve().parents[3]/'sample-data/full-app-test.json').read_text());payload['course_info']['semester']='Fall'
        old=CourseRecord.objects.create(study=self.study,course_code='OLD101',title='Original',payload=payload,created_by=self.author)
        snapshot=build_snapshot(self.study,self.author,approved=True);original=snapshot.content_hash
        endpoint=f'/api/v1/record-workspaces/{self.workspace.pk}/import-study-record/'
        data={'resource':'courses','record_id':str(old.pk)}
        one=self.client.post(endpoint,data,format='json');two=self.client.post(endpoint,data,format='json')
        self.assertEqual(one.status_code,201,one.data);self.assertEqual(one.json()['record_id'],two.json()['record_id']);self.assertEqual(LegacyRecordImport.objects.count(),1)
        old.refresh_from_db();snapshot.refresh_from_db();self.assertEqual(old.study_id,self.study.pk);self.assertEqual(snapshot.content_hash,original)
        new=CourseRecord.objects.get(pk=one.json()['record_id']);self.assertIsNone(new.approved_revision);self.assertEqual(new.workspace_id,self.workspace.pk)
    def test_course_template_cannot_be_used_as_self_study_template(self):
        source=SourceDocument.objects.create(name='Synthetic',source_path='synthetic',sha256='a'*64)
        template=TemplateVersion.objects.create(key='course-spec',name='Course specification',version='1',source=source,source_path='synthetic',sha256='b'*64)
        result=self.client.post('/api/v1/studies/',{'title':'Wrong template','faculty':str(self.faculty.pk),'program':str(self.program.pk),'academic_year':'2027','cycle':'x','framework':str(self.framework.pk),'template':str(template.pk)},format='json')
        self.assertEqual(result.status_code,400)
    def test_return_for_changes_requires_comment_and_independent_reviewer(self):
        row=self.create_course()
        Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='reviewer')
        self.client.post(f'/api/v1/courses/{row["id"]}/submit-record/',{},HTTP_IF_MATCH='1')
        endpoint=f'/api/v1/courses/{row["id"]}/return-record/'
        self.assertEqual(self.client.post(endpoint,{'comment':'Own review'},HTTP_IF_MATCH='1').status_code,400)
        self.client.force_authenticate(self.reviewer)
        self.assertEqual(self.client.post(endpoint,{},HTTP_IF_MATCH='1').status_code,400)
        returned=self.client.post(endpoint,{'comment':'Clarify the assessment method.'},HTTP_IF_MATCH='1')
        self.assertEqual(returned.status_code,200,returned.data)
        self.assertIsNone(returned.json()['submitted_revision'])
        self.assertEqual(returned.json()['review_feedback'],'Clarify the assessment method.')
        self.assertFalse(RecordReview.objects.get().approved)
        self.client.force_authenticate(self.author)
        updated=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'Corrected'},HTTP_IF_MATCH='1')
        self.assertEqual(updated.status_code,200,updated.data)
        self.review('courses',updated.json())
        self.assertEqual(RecordReview.objects.count(),2)
    def test_study_selection_rejects_stale_revision(self):
        row=self.review('courses',self.create_course())
        response=self.client.post(f'/api/v1/studies/{self.study.pk}/records/',{'resource':'courses','record_id':row['id']},format='json',HTTP_IF_MATCH='0')
        self.assertEqual(response.status_code,409)
        self.assertFalse(StudyRecordLink.objects.exists())
    def test_my_assignments_does_not_include_another_members_tasks(self):
        from backend.apps.studies.models import StudyAssignment
        mine=StudyAssignment.objects.create(study=self.study,user=self.author,role='owner')
        StudyAssignment.objects.create(study=self.study,user=self.reviewer,role='reviewer')
        response=self.client.get('/api/v1/assignments/?mine=true')
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual([r['id'] for r in response.json()],[str(mine.pk)])
    def test_legacy_command_preview_rolls_back_then_apply_copies_one_record(self):
        from django.core.management import call_command
        payload=json.loads((Path(__file__).resolve().parents[3]/'sample-data/full-app-test.json').read_text());payload['course_info']['semester']='Fall'
        old=CourseRecord.objects.create(study=self.study,course_code='OLD101',title='Original',payload=payload,created_by=self.author)
        args=['--workspace',str(self.workspace.pk),'--study',str(self.study.pk),'--user',self.author.username,'--resource','courses','--record',str(old.pk)]
        call_command('migrate_study_records',*args,stdout=io.StringIO())
        self.assertFalse(LegacyRecordImport.objects.exists());self.assertEqual(CourseRecord.objects.count(),1)
        call_command('migrate_study_records',*args,'--apply',stdout=io.StringIO())
        self.assertEqual(CourseRecord.objects.count(),2)
        old.refresh_from_db();self.assertEqual(old.study_id,self.study.pk)
    def test_course_package_has_all_retained_folders_without_a_study(self):
        import zipfile
        row=self.create_course()
        with patch('backend.apps.publishing.tasks.dispatch_export'):
            response=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'course_id':row['id'],'scope':'course','kind':'course-package','format':'zip'},format='json')
        self.assertEqual(response.status_code,202,response.data)
        content,manifest,kind=build_artifact(ExportJob.objects.get(pk=response.json()['id']))
        self.assertEqual(kind,'zip')
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            names=package.namelist()
            self.assertGreaterEqual(len({name.split('/')[0] for name in names if '/' in name}),13)
            self.assertTrue(any(name.endswith('.docx') for name in names))
    def test_program_source_cannot_be_selected_by_another_program(self):
        from backend.apps.records.linking import select_record
        from rest_framework.exceptions import ValidationError
        row=self.review('courses',self.create_course())
        other_study=Study.objects.create(title='Other',faculty=self.faculty,program=self.other,academic_year='2026',cycle='test',framework=self.framework,created_by=self.outsider)
        admin=get_user_model().objects.create_superuser(username='synthetic-admin',password='test-only-password')
        version=RecordRevision.objects.get(resource='courses',record_id=row['id'],number=1)
        with self.assertRaises(ValidationError):select_record(other_study,version,admin)
    def test_same_course_from_multiple_semesters_survives_binary_backup_restore(self):
        spring=RecordWorkspace.objects.create(faculty=self.faculty,program=self.program,academic_year='2026',semester='spring',created_by=self.author)
        for scope in (self.workspace,spring):
            evidence,version=self.accepted_evidence(scope)
            self.review('evidence',{'id':str(evidence.pk),'revision':1})
            row=self.create_course(scope)
            row['payload']['_supporting_evidence']={'curriculum_vitae':[{'evidence_id':str(evidence.pk),'version_id':str(version.pk),'name':'test.txt','mime':'text/plain'}]}
            updated=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'payload':row['payload']},format='json',HTTP_IF_MATCH='1')
            self.assertEqual(updated.status_code,200,updated.data)
            row=self.review('courses',updated.json())
            response=self.select('courses',row);self.assertEqual(response.status_code,201,response.data)
            response=self.client.post('/api/v1/datasets/',{'workspace':str(scope.pk),'kind':'profile','code':'PROFILE','title':'Synthetic profile','period':'2026','payload':{'source':'Synthetic source','mission':'Synthetic mission','evidence_versions':[str(version.pk)]}},format='json')
            self.assertEqual(response.status_code,201,response.data)
            response=self.select('datasets',self.review('datasets',response.json()))
            self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(self.study.courses.count(),2)
        self.assertEqual(self.study.courses.values('course_code').distinct().count(),1)
        self.assertEqual(self.study.courses.values('source_scope_key').distinct().count(),2)
        snapshot=build_snapshot(self.study,self.author)
        job=ExportJob.objects.create(study=self.study,snapshot=snapshot,created_by=self.author,kind='study-backup',format='zip')
        content,_,_=build_artifact(job)
        response=self.client.post('/api/v1/exports/restore/',{'file':SimpleUploadedFile('synthetic.zip',content,'application/zip'),'title':'Restored synthetic study','faculty':str(self.faculty.pk),'program':str(self.program.pk),'academic_year':'2027','cycle':'synthetic-restored'},format='multipart')
        self.assertEqual(response.status_code,201,response.data)
        restored=Study.objects.get(pk=response.json()['study_id'])
        self.assertEqual(restored.courses.count(),2)
        self.assertEqual(restored.courses.values('source_scope_key').distinct().count(),2)
        self.assertEqual(restored.evidence.count(),2)
        self.assertEqual(restored.datasets.count(),2)
        self.assertTrue(all(e.current_version.scan_status=='pending' for e in restored.evidence.all()))
        self.assertEqual({c.payload['course_info']['semester'] for c in restored.courses.all()},{'Fall','Spring'})
        self.assertTrue(all(c.history.count()==1 for c in restored.courses.all()))
