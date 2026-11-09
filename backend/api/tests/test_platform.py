"""Security and lifecycle regression tests. All records below are synthetic test fixtures."""
import hashlib
import tempfile
from pathlib import Path
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from backend.apps.organizations.models import Faculty, Program, Membership
from backend.apps.frameworks.models import FrameworkVersion
from backend.apps.studies.models import Study, StudyAssignment, IndicatorResponse, NarrativeRevision
from backend.apps.studies.services import initialize_applicability, readiness, build_snapshot
from backend.apps.evidence.models import Evidence, EvidenceVersion, EvidenceLink

CATALOG={'id':'test-framework','type':'program','standards':[{'id':'S1','code':'1','indicators':[{'id':'I1','code':'1.1','requirements':[{'id':'R1','required':True,'inputMode':'hybrid'}]}]}]}

class PlatformTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User=get_user_model()
        cls.author=User.objects.create_user(username='author',password='Unit-test-Password-379!')
        cls.reviewer=User.objects.create_user(username='reviewer',password='Unit-test-Password-380!')
        cls.viewer=User.objects.create_user(username='viewer',password='Unit-test-Password-381!')
        cls.outsider=User.objects.create_user(username='outsider',password='Unit-test-Password-382!')
        cls.admin=User.objects.create_user(username='admin',password='Unit-test-Password-383!',is_staff=True)
        cls.faculty=Faculty.objects.create(name='Test faculty',code='TEST')
        cls.program=Program.objects.create(faculty=cls.faculty,name='Test program',code='TP')
        cls.other_program=Program.objects.create(faculty=cls.faculty,name='Other test program',code='OP')
        for user,role,program in [(cls.author,'author',cls.program),(cls.reviewer,'reviewer',cls.program),(cls.viewer,'viewer',cls.program),(cls.outsider,'author',cls.other_program)]:
            Membership.objects.create(user=user,faculty=cls.faculty,program=program,role=role)
        cls.framework=FrameworkVersion.objects.create(key='test',type='program',version='test-only',title='Test only',catalog=CATALOG,source_hash='0'*64)
        cls.study=Study.objects.create(title='Synthetic study',faculty=cls.faculty,program=cls.program,academic_year='test-year',cycle='test-cycle',framework=cls.framework,created_by=cls.author)
        StudyAssignment.objects.create(study=cls.study,user=cls.author,standard_id='S1',role='owner')
        initialize_applicability(cls.study)
    def setUp(self):
        self.client=APIClient(); self.client.force_authenticate(self.author)
        self.media=tempfile.TemporaryDirectory(); self.addCleanup(self.media.cleanup)
        self.media_override=override_settings(MEDIA_ROOT=self.media.name); self.media_override.enable(); self.addCleanup(self.media_override.disable)
    def url(self,suffix=''): return f'/api/v1/studies/{self.study.pk}/{suffix}'
    def make_response(self,**extra):
        return self.client.post('/api/v1/responses/',{'study':str(self.study.pk),'indicator_id':'I1','narrative':'Evidence-based evaluation','compliance':'partial',**extra})
    def accepted_version(self):
        asset=Evidence.objects.create(study=self.study,title='Synthetic evidence',code='E1',created_by=self.author)
        data=b'test evidence only'
        version=EvidenceVersion.objects.create(evidence=asset,number=1,file=SimpleUploadedFile('test.txt',data),original_name='test.txt',sha256=hashlib.sha256(data).hexdigest(),size=len(data),scan_status='accepted',created_by=self.author)
        asset.current_version=version; asset.save()
        return version
    def complete_study(self):
        response=self.make_response(); self.assertEqual(response.status_code,201,response.data)
        version=self.accepted_version()
        EvidenceLink.objects.create(study=self.study,indicator_id='I1',requirement_id='R1',evidence_version=version)
        for key in ('profile','methodology','executive_summary','conclusion'):
            result=self.client.post('/api/v1/sections/',{'study':str(self.study.pk),'key':key,'title':key,'content':'Synthetic test content'})
            self.assertEqual(result.status_code,201,result.data)
        self.study.refresh_from_db()
        return response,version
    def test_anonymous_cannot_read_studies(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/v1/studies/').status_code,403)
    def test_program_scope_applies_to_lists_and_detail(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get('/api/v1/studies/').data,[])
        self.assertEqual(self.client.get(self.url()).status_code,404)
    def test_viewer_can_read_but_cannot_write(self):
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get(self.url()).status_code,200)
        self.assertEqual(self.make_response().status_code,403)
    def test_study_scope_cannot_be_changed_or_cross_created(self):
        response=self.client.post('/api/v1/studies/',{'title':'Forbidden','faculty':str(self.faculty.pk),'program':str(self.other_program.pk),'academic_year':'x','cycle':'x','framework':str(self.framework.pk)})
        self.assertIn(response.status_code,(400,403))
    def test_client_cannot_forge_approval_or_revision(self):
        result=self.make_response(verifiedAt='now',revision=999)
        self.assertEqual(result.status_code,201,result.data)
        self.assertEqual(result.data['revision'],1)
        self.assertNotIn('verifiedAt',result.data)
        self.assertFalse(readiness(self.study)['ready'])
    def test_narrative_edits_require_current_revision(self):
        result=self.make_response(); url=f"/api/v1/responses/{result.data['id']}/"
        self.assertEqual(self.client.patch(url,{'narrative':'Stale write'}).status_code,409)
        update=self.client.patch(url,{'narrative':'New revision'},HTTP_IF_MATCH='1')
        self.assertEqual(update.status_code,200,update.data); self.assertEqual(update.data['revision'],2)
        self.assertEqual(self.client.patch(url,{'narrative':'Stale write'},HTTP_IF_MATCH='1').status_code,409)
        self.assertEqual(NarrativeRevision.objects.count(),2)
    def test_notes_do_not_satisfy_file_requirement(self):
        self.make_response(requirement_answers={'R1':{'notes':'We promise a file'}})
        self.assertIn('R1: accepted evidence file is missing',readiness(self.study)['indicators'][0]['missing'])
    def test_not_applicable_requires_reason(self):
        result=self.make_response(requirement_answers={'R1':{'not_applicable':True}})
        self.assertEqual(result.status_code,400)
    def test_readiness_detects_corrupt_file(self):
        _,version=self.complete_study(); self.assertTrue(readiness(self.study)['ready'])
        Path(version.file.path).write_bytes(b'corrupted')
        self.assertFalse(readiness(self.study)['ready'])
    def test_scanner_outage_fails_closed(self):
        with patch('backend.apps.evidence.services.socket.create_connection',side_effect=OSError('offline')):
            result=self.client.post('/api/v1/evidence/',{'study':str(self.study.pk),'title':'Test','code':'E1','file':SimpleUploadedFile('test.txt',b'clean test')},format='multipart')
        self.assertEqual(result.status_code,201,result.data)
        self.assertEqual(result.data['versions'][0]['scan_status'],'pending')
        evidence=Evidence.objects.get(pk=result.data['id'])
        from backend.apps.evidence.tasks import scan_evidence
        with patch('backend.apps.evidence.services.socket.create_connection',side_effect=OSError('offline')):
            scan_evidence.run(str(evidence.current_version_id))
        evidence.current_version.refresh_from_db()
        self.assertEqual(evidence.current_version.scan_status,'error')
        self.assertEqual(self.client.get(f'/api/v1/evidence/{evidence.pk}/download/').status_code,404)
        linked=self.client.post('/api/v1/evidence-links/',{'study':str(self.study.pk),'indicator_id':'I1','requirement_id':'R1','evidence_version':result.data['versions'][0]['id']})
        self.assertEqual(linked.status_code,400)
    def test_mismatched_signature_is_rejected(self):
        result=self.client.post('/api/v1/evidence/',{'study':str(self.study.pk),'title':'Test','code':'E1','file':SimpleUploadedFile('test.pdf',b'not a PDF')},format='multipart')
        self.assertEqual(result.status_code,400); self.assertEqual(Evidence.objects.count(),0)
    def test_cross_study_evidence_link_is_denied(self):
        version=self.accepted_version()
        other=Study.objects.create(title='Other',faculty=self.faculty,program=self.other_program,academic_year='x',cycle='x',framework=self.framework,created_by=self.outsider)
        StudyAssignment.objects.create(study=other,user=self.outsider,standard_id='S1',role='owner')
        self.client.force_authenticate(self.outsider)
        result=self.client.post('/api/v1/evidence-links/',{'study':str(other.pk),'indicator_id':'I1','requirement_id':'R1','evidence_version':str(version.pk)})
        self.assertEqual(result.status_code,400)
    def test_unrelated_user_cannot_download_evidence(self):
        version=self.accepted_version(); self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f'/api/v1/evidence/{version.evidence_id}/download/').status_code,404)
    def test_approval_is_revision_bound_and_edit_invalidates_current_approval(self):
        result,_=self.complete_study()
        submit=self.client.post(self.url('submit/'),{},HTTP_IF_MATCH=str(self.study.revision)); self.assertEqual(submit.status_code,200,submit.data)
        self.client.force_authenticate(self.reviewer)
        approval=self.client.post(self.url('approve/'),{},HTTP_IF_MATCH=str(self.study.revision)); self.assertEqual(approval.status_code,200,approval.data)
        snapshot=self.study.snapshots.get(pk=approval.data['snapshot']); self.assertTrue(snapshot.approved)
        with self.assertRaises(ValueError): snapshot.save()
        self.client.force_authenticate(self.author)
        edit=self.client.patch(f"/api/v1/responses/{result.data['id']}/",{'narrative':'Revised'},HTTP_IF_MATCH='1'); self.assertEqual(edit.status_code,200,edit.data)
        self.study.refresh_from_db(); self.assertEqual(self.study.status,'draft'); self.assertNotEqual(snapshot.revision,self.study.revision)
    def test_author_cannot_self_approve(self):
        self.complete_study(); Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='reviewer')
        self.client.post(self.url('submit/'),{},HTTP_IF_MATCH=str(self.study.revision))
        result=self.client.post(self.url('approve/'),{},HTTP_IF_MATCH=str(self.study.revision))
        self.assertEqual(result.status_code,400)
    def test_approval_cannot_be_created_through_review_endpoint(self):
        self.client.force_authenticate(self.reviewer)
        result=self.client.post('/api/v1/reviews/',{'study':str(self.study.pk),'decision':'approved','comment':'Forged'})
        self.assertEqual(result.status_code,400)
    def test_invalid_numeric_draft_is_preserved_but_cannot_generate(self):
        result=self.client.post('/api/v1/courses/',{'study':str(self.study.pk),'course_code':'T1','title':'Test','payload':{'course_info':{'credit_theoretical':'bad'}}})
        self.assertEqual(result.status_code,201)
        self.assertEqual(result.json()['payload']['course_info']['credit_theoretical'],'bad')
        from backend.models.course_data import FullCourseData
        from backend.generators.common import enforce_valid
        from fastapi import HTTPException
        with self.assertRaises(HTTPException):
            enforce_valid(FullCourseData.model_validate(result.json()['payload']),'course-spec')
    def test_kpi_requires_provenance_and_positive_denominator(self):
        result=self.client.post('/api/v1/kpis/',{'study':str(self.study.pk),'code':'K1','title':'Test','actual':'1','denominator':'0','period':'test'})
        self.assertEqual(result.status_code,400)
    def test_survey_counts_are_validated(self):
        result=self.client.post('/api/v1/surveys/',{'study':str(self.study.pk),'title':'Test','audience':'Test','period':'test','invited':1,'responses':2})
        self.assertEqual(result.status_code,400)
    def test_user_creation_is_admin_only(self):
        result=self.client.post('/api/v1/users/',{'username':'unauthorized','password':'Very-strong-password-232!'})
        self.assertEqual(result.status_code,403)
    def test_login_requires_csrf_and_rotates_session(self):
        client=APIClient(enforce_csrf_checks=True)
        self.assertEqual(client.post('/api/v1/auth/login/',{'username':'author','password':'Unit-test-Password-379!'}).status_code,403)
        csrf=client.get('/api/v1/auth/csrf/').data['csrfToken']
        login=client.post('/api/v1/auth/login/',{'username':'author','password':'Unit-test-Password-379!'},HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(login.status_code,200,login.data)
        self.assertIn('sessionid',client.cookies)
        self.assertEqual(client.get('/api/v1/auth/me/').data['username'],'author')
    def test_institutional_profile_preserves_standard_numbering(self):
        catalog={'id':'inst-test','type':'institutional','standards':[{'id':'INST-11','code':'11','indicators':[{'id':'INST-11-1'}]},{'id':'INST-12','code':'12','indicators':[{'id':'INST-12-1'}]}]}
        framework=FrameworkVersion.objects.create(key='inst-test',type='institutional',version='test',title='test',catalog=catalog,source_hash='1'*64)
        self.client.force_authenticate(self.admin)
        result=self.client.post('/api/v1/studies/',{'title':'Test institution','faculty':str(self.faculty.pk),'academic_year':'test','cycle':'test','framework':str(framework.pk),'profile':'faculty_without_postgraduate'})
        self.assertEqual(result.status_code,201,result.data)
        study=Study.objects.get(pk=result.data['id'])
        self.assertFalse(study.applicability.get(indicator_id='INST-11-1').applicable)
        self.assertTrue(study.applicability.get(indicator_id='INST-12-1').applicable)
    def test_course_supporting_evidence_is_preserved_and_scoped(self):
        version=self.accepted_version()
        refs={'curriculum_vitae':[{'evidence_id':str(version.evidence_id),'version_id':str(version.pk),'name':'test.txt','mime':'text/plain'}]}
        result=self.client.post('/api/v1/courses/',{'study':str(self.study.pk),'course_code':'T1','title':'Test','payload':{'_supporting_evidence':refs}})
        self.assertEqual(result.status_code,201,result.data)
        self.assertEqual(result.data['payload']['_supporting_evidence'],refs)
        self.client.force_authenticate(self.outsider)
        other=Study.objects.create(title='Other',faculty=self.faculty,program=self.other_program,academic_year='x',cycle='x',framework=self.framework,created_by=self.outsider)
        denied=self.client.post('/api/v1/courses/',{'study':str(other.pk),'course_code':'T1','title':'Test','payload':{'_supporting_evidence':refs}})
        self.assertEqual(denied.status_code,400)
    def test_snapshot_is_deterministic_without_content_changes(self):
        self.complete_study()
        first=build_snapshot(self.study,self.author); second=build_snapshot(self.study,self.author)
        self.assertEqual(first.content_hash,second.content_hash)
    def test_office_archive_active_content_is_rejected(self):
        import io,zipfile
        blob=io.BytesIO()
        with zipfile.ZipFile(blob,'w') as archive:
            archive.writestr('word/document.xml','<document/>')
            archive.writestr('word/vbaProject.bin',b'active content')
        result=self.client.post('/api/v1/evidence/',{'study':str(self.study.pk),'title':'Test','code':'E1','file':SimpleUploadedFile('test.docx',blob.getvalue())},format='multipart')
        self.assertEqual(result.status_code,400)
    def test_institutional_nullable_unique_constraint(self):
        from django.db import IntegrityError,transaction
        framework=FrameworkVersion.objects.create(key='inst-test',type='institutional',version='test',title='test',catalog={'standards':[]},source_hash='2'*64)
        values={'title':'Test','faculty':self.faculty,'academic_year':'y','cycle':'c','framework':framework,'created_by':self.author}
        Study.objects.create(**values)
        with self.assertRaises(IntegrityError),transaction.atomic(): Study.objects.create(**values)
    def test_scan_outbox_survives_broker_outage(self):
        from backend.apps.evidence.tasks import reconcile_pending_scans
        with patch('backend.apps.evidence.tasks.scan_evidence.apply_async',side_effect=ConnectionError('test broker unavailable')):
            with self.captureOnCommitCallbacks(execute=True):
                result=self.client.post('/api/v1/evidence/',{'study':str(self.study.pk),'title':'Queued','code':'Q1','file':SimpleUploadedFile('test.txt',b'test only')},format='multipart')
        self.assertEqual(result.status_code,201,result.data)
        version=EvidenceVersion.objects.get(pk=result.data['versions'][0]['id'])
        self.assertEqual(version.scan_status,'pending'); self.assertEqual(version.scan_attempts,0)
        with patch('backend.apps.evidence.tasks.dispatch_scan',return_value=True) as dispatch:
            self.assertEqual(reconcile_pending_scans.run(),1)
            dispatch.assert_called_once()
    def test_background_scan_retries_are_bounded_and_leased(self):
        from backend.apps.evidence.tasks import scan_evidence
        version=self.accepted_version(); version.scan_status='pending'; version.save(update_fields=['scan_status'])
        with patch('backend.apps.evidence.services.socket.create_connection',side_effect=OSError('offline')):
            scan_evidence.run(str(version.pk)); scan_evidence.run(str(version.pk))
        version.refresh_from_db(); self.assertEqual(version.scan_attempts,1); self.assertEqual(version.scan_status,'error')
        self.assertIsNotNone(version.next_scan_at)
    def test_background_scan_accepts_only_explicit_clean_response(self):
        from backend.apps.evidence.tasks import scan_evidence
        version=self.accepted_version(); version.scan_status='pending'; version.save(update_fields=['scan_status'])
        with patch('backend.apps.evidence.services.socket.create_connection') as connect:
            connect.return_value.__enter__.return_value.recv.return_value=b'stream: OK\0'
            scan_evidence.run(str(version.pk))
        version.refresh_from_db(); self.assertEqual(version.scan_status,'accepted')
        self.assertEqual(version.scan_attempts,1)
    def test_evidence_download_rejects_changed_bytes(self):
        version=self.accepted_version(); Path(version.file.path).write_bytes(b'changed')
        self.assertEqual(self.client.get(f'/api/v1/evidence/{version.evidence_id}/download/').status_code,409)

    def test_requirement_waiver_needs_independent_reviewer_and_exact_reason(self):
        result=self.make_response(requirement_answers={'R1':{'not_applicable':True,'reason':'Confirmed scope exclusion'}})
        self.assertEqual(result.status_code,201,result.data)
        self.assertFalse(readiness(self.study)['indicators'][0]['ready'])
        data={'study':str(self.study.pk),'indicator_id':'I1','requirement_id':'R1','reason':'Confirmed scope exclusion','approved':True}
        self.assertEqual(self.client.post('/api/v1/waivers/',data).status_code,403)
        self.client.force_authenticate(self.reviewer)
        self.assertEqual(self.client.post('/api/v1/waivers/',data).status_code,201)
        self.assertTrue(readiness(self.study)['indicators'][0]['ready'])
        self.client.force_authenticate(self.author)
        response=self.study.responses.get(); data=response.requirement_answers
        data['R1']['reason']='A different reason'
        response.requirement_answers=data; response.save()
        self.assertFalse(readiness(self.study)['indicators'][0]['ready'])

    def test_author_cannot_exclude_entire_indicator(self):
        item=self.study.applicability.get(indicator_id='I1')
        result=self.client.patch(f'/api/v1/applicability/{item.id}/',{'applicable':False,'reason':'Author cannot approve this'})
        self.assertEqual(result.status_code,403)
