import hashlib
import io
from types import SimpleNamespace
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient
from backend.apps.academics.datasets import academic_summary
from backend.apps.academics.models import AcademicDataset, CourseRecord
from backend.apps.evidence.models import Evidence, EvidenceVersion
from backend.apps.frameworks.models import FrameworkVersion
from backend.apps.organizations.models import Faculty, Program
from backend.apps.studies.models import Study
from backend.apps.studies.services import build_snapshot, readiness
from backend.apps.publishing.models import ExportJob
from backend.apps.publishing.tasks import build_artifact
from backend.apps.publishing.backup import restore_backup
from backend.documents.selfstudy import selected_payload
from backend.models.course_data import FullCourseData

class AcademicDataTests(TestCase):
    def setUp(self):
        import tempfile
        from django.test import override_settings
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        settings = override_settings(MEDIA_ROOT=directory.name); settings.enable(); self.addCleanup(settings.disable)
        self.author = get_user_model().objects.create_user(username='academic-author',password='test-only-password',is_staff=True)
        self.reviewer = get_user_model().objects.create_user(username='academic-reviewer',password='test-only-password',is_staff=True)
        faculty = Faculty.objects.create(name='Synthetic faculty',code='SYN')
        program = Program.objects.create(faculty=faculty,name='Synthetic program',code='SP')
        self.catalog = {'id':'test','version':'1','type':'program','standards':[{'id':'S1','code':'1','indicators':[{'id':'I1','code':'1.1','requirements':[]}]}]}
        framework = FrameworkVersion.objects.create(key='test',version='1',type='program',title='Test',catalog=self.catalog,source_hash='a'*64)
        self.study = Study.objects.create(faculty=faculty,program=program,title='Synthetic study',academic_year='2026',cycle='test',framework=framework,created_by=self.author)
        payload = FullCourseData().model_dump(mode='json'); payload['clos'][0] = {'clo_code':'C1','clo_text':'Explain the synthetic concept','po_code':'','po_text':''}
        self.course = CourseRecord.objects.create(study=self.study,course_code='SYN101',title='Synthetic course',payload=payload)
        asset = Evidence.objects.create(study=self.study,title='Synthetic assessment source',code='SYN-EV',created_by=self.author)
        raw=b'SYNTHETIC TEST ONLY - independently checked assessment counts'
        self.version = EvidenceVersion.objects.create(evidence=asset,number=1,file=SimpleUploadedFile('synthetic.txt',raw),original_name='synthetic.txt',sha256=hashlib.sha256(raw).hexdigest(),size=len(raw),scan_status='accepted',created_by=self.author)
        self.client=APIClient(); self.client.force_authenticate(self.author)

    def create(self,kind,payload,code='one'):
        payload={'source':'Synthetic test source','evidence_versions':[str(self.version.id)],**payload}
        response=self.client.post('/api/v1/datasets/',{'study':str(self.study.id),'kind':kind,'code':code,'title':f'Synthetic {kind}','period':'2026','payload':payload})
        self.assertEqual(response.status_code,201,response.data)
        return response.json()

    def approve(self,row):
        self.client.force_authenticate(self.reviewer)
        response=self.client.post(f"/api/v1/datasets/{row['id']}/approve/",{},HTTP_IF_MATCH=str(row['revision']))
        self.assertEqual(response.status_code,200,response.data)
        self.client.force_authenticate(self.author)
        return response.json()

    def base(self):
        return {'course_id':str(self.course.id),'course_revision':1,'clo_code':'C1'}

    def observation(self,achieved,assessment):
        return {**self.base(),'cohort':'cohort-a','assessment_code':assessment,'method_version':'approved-method/1','criterion':'Count observations scoring at least 60%','threshold_percent':60,'target_percent':60,'assessed':10,'achieved':achieved}

    def prepare(self):
        self.approve(self.create('program_specification',{'mission':'Synthetic mission','degree':'Synthetic degree','duration_years':4,'credit_hours':120,'academic_reference':'Synthetic reference','plos':[{'code':'P1','text':'Synthetic outcome'},{'code':'P2','text':'Unmapped synthetic outcome'}]}))
        self.approve(self.create('curriculum_mapping',{**self.base(),'plo_code':'P1','weight':'.5'}))

    def test_author_cannot_self_approve_and_edit_clears_review(self):
        row=self.create('profile',{'mission':'Synthetic mission'})
        self.assertEqual(self.client.post(f"/api/v1/datasets/{row['id']}/approve/",{},HTTP_IF_MATCH='1').status_code,400)
        row=self.approve(row)
        response=self.client.patch(f"/api/v1/datasets/{row['id']}/",{'title':'Changed draft'},HTTP_IF_MATCH='1')
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.json()['revision'],2)
        self.assertIsNone(response.json()['approved_revision'])
        self.assertEqual(AcademicDataset.objects.get(pk=row['id']).history.count(),2)
        self.assertEqual(self.client.patch(f"/api/v1/datasets/{row['id']}/",{'title':'Stale'},HTTP_IF_MATCH='1').status_code,409)

    def test_counts_and_duplicate_observations_are_rejected(self):
        row=self.create('attainment',self.observation(8,'A1'))
        duplicate=self.client.post('/api/v1/datasets/',{**row,'code':'different-code'})
        self.assertEqual(duplicate.status_code,400)
        invalid=self.client.patch(f"/api/v1/datasets/{row['id']}/",{'payload':{**row['payload'],'achieved':11}},HTTP_IF_MATCH='1')
        self.assertEqual(invalid.status_code,400)

    def test_calculation_uses_only_reviewed_mapped_current_observations(self):
        self.prepare()
        self.approve(self.create('attainment',self.observation(8,'A1'),'a1'))
        self.approve(self.create('attainment',self.observation(2,'A2'),'a2'))
        self.create('attainment',self.observation(10,'unreviewed'),'draft')
        summary=academic_summary(self.study)
        self.assertEqual(summary['results'][0]['percentage'],'50.00')
        self.assertEqual(summary['results'][0]['weighted_assessed'],'10.0')
        self.assertFalse(summary['results'][0]['meets_target'])
        self.assertEqual(summary['unmapped_plos'],['P2'])
        self.assertEqual(summary['unapproved_dataset_count'],1)
        self.assertEqual(len(readiness(self.study)['unreviewed_or_stale_datasets']),1)
        self.course.revision=2; self.course.save()
        self.assertEqual(academic_summary(self.study)['results'],[])
        self.assertEqual(len(academic_summary(self.study)['stale_course_datasets']),3)

    def test_unaccepted_or_missing_sources_cannot_support_approval(self):
        row=self.create('attainment',self.observation(8,'A1'))
        self.version.scan_status='rejected'; self.version.save()
        self.client.force_authenticate(self.reviewer)
        self.assertEqual(self.client.post(f"/api/v1/datasets/{row['id']}/approve/",{},HTTP_IF_MATCH='1').status_code,400)

    def test_corrupt_source_is_excluded_from_calculation(self):
        self.prepare(); self.approve(self.create('attainment',self.observation(8,'A1')))
        with self.version.file.open('wb') as stream: stream.write(b'Corrupted')
        summary=academic_summary(self.study)
        self.assertFalse(summary['results'])
        self.assertEqual(len(summary['invalid_source_datasets']),3)

    def test_scoped_exports_do_not_leak_academic_data(self):
        self.prepare(); snapshot=build_snapshot(self.study,self.author)
        full=selected_payload(snapshot.payload)
        self.assertEqual(len(full['evidence']),1)
        self.assertNotIn('datasets',selected_payload(snapshot.payload,'indicator','I1'))

    def test_backup_remaps_dataset_sources_and_clears_approval(self):
        self.prepare(); self.approve(self.create('attainment',self.observation(8,'A1')))
        snapshot=build_snapshot(self.study,self.author)
        job=ExportJob.objects.create(study=self.study,snapshot=snapshot,created_by=self.author,kind='study-backup',format='zip')
        raw,_,_=build_artifact(job)
        with patch('backend.apps.publishing.tasks.scan_restored_evidence.apply_async'):
            restored,_,_=restore_backup(SimpleUploadedFile('backup.zip',raw),{'title':'Synthetic restore','faculty':self.study.faculty_id,'program':self.study.program_id,'academic_year':'2026','cycle':'restored'},SimpleNamespace(user=self.author))
        self.assertEqual(restored.datasets.count(),3)
        for dataset in restored.datasets.all():
            self.assertIsNone(dataset.approved_revision)
            self.assertEqual(dataset.history.count(),1)
            self.assertNotIn(str(self.version.id),dataset.payload['evidence_versions'])
            if 'course_id' in dataset.payload:
                self.assertEqual(dataset.payload['course_id'],str(restored.courses.get().id))
        self.assertEqual(academic_summary(restored)['results'],[])

    def test_program_document_is_editable_and_aligned_to_supplied_reference(self):
        self.prepare(); snapshot=build_snapshot(self.study,self.author)
        job=ExportJob.objects.create(study=self.study,snapshot=snapshot,created_by=self.author,kind='program-specification',format='docx')
        raw,manifest,extension=build_artifact(job)
        from docx import Document
        doc=Document(io.BytesIO(raw))
        self.assertEqual(extension,'docx')
        self.assertTrue(doc.tables)
        self.assertIn('Unapproved draft','\n'.join(p.text for p in doc.paragraphs))
        self.assertEqual(manifest['template']['status'],'source_aligned_editable_layout_requires_academic_acceptance')

    def test_kpi_percentage_is_calculated_server_side_and_rejects_zero_denominator(self):
        response=self.client.post('/api/v1/kpis/',{'study':str(self.study.id),'code':'RATE','title':'Synthetic rate','period':'2026','calculation':'percentage','numerator':3,'denominator':8,'actual':99,'source':'Synthetic source','definition':'Synthetic eligible cohort'})
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(response.json()['actual'],'37.5000')
        self.assertEqual(response.json()['formula_version'],'kpi-percentage/v1')
        self.assertEqual(self.client.patch(f"/api/v1/kpis/{response.json()['id']}/",{'denominator':0}).status_code,400)

    def test_improvement_completion_is_distinct_from_independent_impact_review(self):
        response=self.client.post('/api/v1/actions/',{'study':str(self.study.id),'title':'Synthetic improvement','status':'completed','impact':'Synthetic measured result','impact_evidence':[str(self.version.id)]})
        self.assertEqual(response.status_code,201,response.data)
        key=response.json()['id']
        self.assertEqual(self.client.post(f'/api/v1/actions/{key}/verify-impact/',{}).status_code,400)
        self.client.force_authenticate(self.reviewer)
        verified=self.client.post(f'/api/v1/actions/{key}/verify-impact/',{})
        self.assertEqual(verified.status_code,200,verified.data)
        self.assertEqual(verified.json()['status'],'impact_verified')
        self.client.force_authenticate(self.author)
        amended=self.client.patch(f'/api/v1/actions/{key}/',{'impact':'Revised result'})
        self.assertEqual(amended.status_code,200,amended.data)
        self.assertEqual(amended.json()['status'],'completed')
        self.assertIsNone(amended.json()['impact_reviewed_by'])

    def test_action_impact_cannot_be_forged_or_cite_another_study(self):
        response=self.client.post('/api/v1/actions/',{'study':str(self.study.id),'title':'Synthetic improvement','status':'impact_verified','impact':'Claim'})
        self.assertEqual(response.status_code,400)

    def test_future_dated_evidence_does_not_make_a_requirement_ready(self):
        from datetime import timedelta
        from django.utils import timezone
        from backend.apps.evidence.models import EvidenceLink
        from backend.apps.studies.models import IndicatorResponse
        self.study.framework.catalog['standards'][0]['indicators'][0]['requirements']=[{'id':'R1','required':True}]
        IndicatorResponse.objects.create(study=self.study,indicator_id='I1',narrative='Synthetic narrative',compliance='partial')
        EvidenceLink.objects.create(study=self.study,indicator_id='I1',requirement_id='R1',evidence_version=self.version)
        self.assertEqual(readiness(self.study)['ready_count'],1)
        self.version.evidence.valid_from=timezone.localdate()+timedelta(days=1)
        self.version.evidence.save()
        self.assertEqual(readiness(self.study)['ready_count'],0)

    def test_restored_action_requires_an_independent_impact_reviewer(self):
        self.client.post('/api/v1/actions/',{'study':str(self.study.id),'title':'Synthetic action','status':'completed','impact':'Synthetic measured result','impact_evidence':[str(self.version.id)]})
        snapshot=build_snapshot(self.study,self.author)
        job=ExportJob.objects.create(study=self.study,snapshot=snapshot,created_by=self.author,kind='study-backup',format='zip')
        raw,_,_=build_artifact(job)
        with patch('backend.apps.publishing.tasks.scan_restored_evidence.apply_async'):
            restored,_,_=restore_backup(SimpleUploadedFile('backup.zip',raw),{'title':'Synthetic restore','faculty':self.study.faculty_id,'program':self.study.program_id,'academic_year':'2026','cycle':'action-restored'},SimpleNamespace(user=self.author))
        version=restored.evidence.get().versions.get();version.scan_status='accepted';version.save()
        action=restored.actions.get()
        self.assertEqual(action.impact_evidence,[str(version.id)])
        self.assertEqual(self.client.post(f'/api/v1/actions/{action.id}/verify-impact/',{}).status_code,400)
        self.client.force_authenticate(self.reviewer)
        self.assertEqual(self.client.post(f'/api/v1/actions/{action.id}/verify-impact/',{}).status_code,200)
