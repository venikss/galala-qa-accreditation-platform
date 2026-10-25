"""Academic completeness, safe unselection and generated-evidence regressions."""
import json
from unittest.mock import patch
from django.core.files.base import ContentFile
from django.test import TestCase
from django.contrib.auth import get_user_model
from backend.apps.records.tests import IndependentRecordTests as RecordFixture
from backend.apps.records.models import StudyCollectionPlan,CollectionPlanConfirmation,RecordWorkspace,StudyRecordLink,RecordRevision
from backend.apps.studies.services import readiness,build_snapshot
from backend.apps.studies.models import Study,IndicatorResponse
from backend.apps.selfstudy.models import StudySection
from backend.apps.academics.models import CourseRecord
from backend.apps.evidence.models import Evidence
from backend.apps.publishing.models import ExportJob,GeneratedEvidence
from backend.apps.publishing.tasks import build_artifact
import hashlib

class WorkflowFixture(TestCase):
    setUpTestData=classmethod(RecordFixture.setUpTestData.__func__)
    setUp=RecordFixture.setUp
    create_course=RecordFixture.create_course
    review=RecordFixture.review
    select=RecordFixture.select
    accepted_evidence=RecordFixture.accepted_evidence

del RecordFixture

class CollectionTests(WorkflowFixture):
    def rule(self,**patch):
        return {'key':'course-files','title':'Synthetic course requirements','resource':'courses','dataset_kind':'','codes':['SYN101'],'periods':[{'academic_year':'2026','semester':'fall'}],'minimum':1,'standard_id':'S1','program':str(self.program.pk),**patch}
    def plan(self,rules=None):
        self.study.refresh_from_db()
        result=self.client.put(f'/api/v1/studies/{self.study.pk}/collection-plan/',{'rules':rules or [self.rule()],'rationale':'Synthetic curriculum inventory, agreed test period.'},format='json',HTTP_IF_MATCH=str(self.study.revision))
        self.assertEqual(result.status_code,200,result.data)
        return result.json()
    def confirm(self):
        self.client.force_authenticate(self.reviewer);self.study.refresh_from_db()
        result=self.client.post(f'/api/v1/studies/{self.study.pk}/collection-plan/confirm/',{'comment':'Checked against synthetic curriculum inventory.'},HTTP_IF_MATCH=str(self.study.revision))
        self.assertEqual(result.status_code,200,result.data)
        self.client.force_authenticate(self.author)
        self.study.refresh_from_db()
        return result.json()
    def collection(self):
        self.study.refresh_from_db();return readiness(self.study)['collection']
    def complete_legacy_report(self):
        IndicatorResponse.objects.create(study=self.study,indicator_id='I1',narrative='Synthetic complete narrative',compliance='fulfilled')
        for key in ('profile','methodology','executive_summary','conclusion'):StudySection.objects.create(study=self.study,key=key,title=key,content='Synthetic test only')
    def test_required_plan_blocks_approval_even_when_narratives_and_sections_are_complete(self):
        self.complete_legacy_report();self.study.collection_plan_required=True;self.study.save()
        self.assertFalse(readiness(self.study)['ready'])
        self.assertFalse(self.collection()['configured'])
        self.plan();self.confirm();self.assertFalse(readiness(self.study)['ready'])
        row=self.review('courses',self.create_course());self.select('courses',row)
        self.assertTrue(readiness(self.study)['ready'])
    def test_api_new_study_requires_plan_and_cannot_disable_it(self):
        result=self.client.post('/api/v1/studies/',{'title':'New synthetic','faculty':str(self.faculty.pk),'program':str(self.program.pk),'academic_year':'2027','cycle':'new','framework':str(self.framework.pk),'collection_plan_required':False},format='json')
        self.assertEqual(result.status_code,201,result.data);self.assertTrue(result.json()['collection_plan_required'])
    def test_wrong_period_and_unreviewed_sources_do_not_satisfy_requirement(self):
        self.plan([self.rule(periods=[{'academic_year':'2026','semester':'spring'}])]);self.confirm()
        row=self.review('courses',self.create_course());self.select('courses',row)
        self.assertFalse(self.collection()['ready']);self.assertEqual(self.collection()['results'][0]['missing_codes'],['SYN101'])
        self.plan();self.confirm();self.assertTrue(self.collection()['ready'],self.collection())
        target=self.study.courses.get();target.approved_revision=None;target.save()
        result=self.collection()['results'][0];self.assertFalse(result['ready']);self.assertEqual(result['unreviewed_ids'],[str(target.pk)])
    def test_each_period_and_each_named_code_is_required(self):
        self.plan([self.rule(codes=['SYN101','SYN102'],periods=[{'academic_year':'2026','semester':'fall'},{'academic_year':'2026','semester':'spring'}])]);self.confirm()
        self.select('courses',self.review('courses',self.create_course()))
        rows=self.collection()['results'];self.assertEqual(len(rows),2);self.assertEqual(rows[0]['missing_codes'],['SYN102']);self.assertEqual(rows[1]['missing_codes'],['SYN101','SYN102'])
    def test_plan_revision_and_confirmation_are_independent_and_frozen(self):
        plan=self.plan();self.study.refresh_from_db()
        response=self.client.post(f'/api/v1/studies/{self.study.pk}/collection-plan/confirm/',{'comment':'Self confirmation'},HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,403)
        self.confirm();snapshot=build_snapshot(self.study,self.author);saved=json.dumps(snapshot.payload,sort_keys=True)
        self.plan([self.rule(minimum=2)])
        self.assertFalse(self.collection()['confirmed']);snapshot.refresh_from_db();self.assertEqual(json.dumps(snapshot.payload,sort_keys=True),saved)
        self.assertTrue(snapshot.payload['collection_plan']['confirmed']);self.assertEqual(StudyCollectionPlan.objects.count(),2);self.assertEqual(CollectionPlanConfirmation.objects.count(),1)
        self.client.force_authenticate(self.reviewer)
        with self.assertRaises(ValueError):CollectionPlanConfirmation.objects.get().save()
    def test_author_with_reviewer_role_cannot_confirm_own_plan(self):
        from backend.apps.organizations.models import Membership
        from rest_framework.exceptions import ValidationError
        Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='reviewer')
        self.plan();self.study.refresh_from_db()
        response=self.client.post(f'/api/v1/studies/{self.study.pk}/collection-plan/confirm/',{'comment':'Own plan'},HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,400)
    def test_plan_rejects_invalid_scope_duplicate_keys_and_stale_updates(self):
        url=f'/api/v1/studies/{self.study.pk}/collection-plan/'
        for rules in ([self.rule(program=str(self.other.pk))],[self.rule(),self.rule()],[self.rule(resource='courses',dataset_kind='profile')],[self.rule(standard_id='NOPE')]):
            self.study.refresh_from_db();result=self.client.put(url,{'rules':rules,'rationale':'Invalid synthetic input'},format='json',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(result.status_code,400,result.data)
        result=self.client.put(url,{'rules':[self.rule()],'rationale':'Stale edit'},format='json',HTTP_IF_MATCH='0');self.assertEqual(result.status_code,409)
    def test_viewer_and_other_program_cannot_edit_or_inspect_plan(self):
        self.plan();self.client.force_authenticate(self.viewer)
        self.study.refresh_from_db();result=self.client.put(f'/api/v1/studies/{self.study.pk}/collection-plan/',{},format='json',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(result.status_code,403)
        self.client.force_authenticate(self.outsider);self.assertEqual(self.client.get(f'/api/v1/studies/{self.study.pk}/collection-plan/').status_code,404)
    def test_invalid_source_file_is_excluded_from_required_evidence(self):
        asset,version=self.accepted_evidence();row={'id':str(asset.pk),'revision':1};self.review('evidence',row);self.select('evidence',row)
        self.plan([self.rule(resource='evidence',codes=['EV1'])]);self.confirm();self.assertTrue(self.collection()['ready'],self.collection())
        version.file.storage.delete(version.file.name);self.assertFalse(self.collection()['ready'])
    def test_new_source_draft_does_not_change_collection_coverage(self):
        row=self.review('courses',self.create_course());self.select('courses',row);self.plan();self.confirm();self.assertTrue(self.collection()['ready'],self.collection())
        self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'New draft'},HTTP_IF_MATCH='1')
        self.assertTrue(self.collection()['ready'],self.collection())
    def test_legacy_readiness_is_preserved_until_explicit_plan_adoption(self):
        self.complete_legacy_report();self.assertTrue(readiness(self.study)['ready']);self.plan();self.assertFalse(readiness(self.study)['ready'])
    def test_approval_endpoint_cannot_bypass_missing_collection_requirements(self):
        self.complete_legacy_report();self.study.collection_plan_required=True;self.study.status='in_review';self.study.save()
        self.client.force_authenticate(self.reviewer)
        response=self.client.post(f'/api/v1/studies/{self.study.pk}/approve/',{},HTTP_IF_MATCH=str(self.study.revision))
        self.assertEqual(response.status_code,400,response.data)
        self.assertFalse(self.study.snapshots.filter(approved=True).exists())
    def test_selected_reviewer_attribution_migration_uses_source_decision(self):
        from django.apps import apps
        from django.db import connection
        import importlib
        row=self.review('courses',self.create_course());self.select('courses',row)
        target=self.study.courses.get();self.assertEqual(target.approved_by_id,self.reviewer.pk)
        CourseRecord.objects.filter(pk=target.pk).update(approved_by=None)
        migration=importlib.import_module('backend.apps.records.migrations.0007_restore_selected_reviewer_attribution')
        from types import SimpleNamespace
        migration.restore_attribution(apps,SimpleNamespace(connection=connection))
        target.refresh_from_db();self.assertEqual(target.approved_by_id,self.reviewer.pk)

class SelectionTests(WorkflowFixture):
    def test_unselect_preserves_original_projection_history_and_snapshot_then_reselects(self):
        row=self.review('courses',self.create_course());self.select('courses',row)
        link=self.study.record_links.get();target=self.study.courses.get();snapshot=build_snapshot(self.study,self.author);digest=snapshot.content_hash
        self.study.refresh_from_db();url=f'/api/v1/studies/{self.study.pk}/records/{link.pk}/'
        self.assertEqual(self.client.delete(url,HTTP_IF_MATCH='0').status_code,409)
        self.assertEqual(self.client.delete(url,HTTP_IF_MATCH=str(self.study.revision)).status_code,204)
        self.assertFalse(self.study.courses.exists());self.assertTrue(CourseRecord.all_objects.get(pk=target.pk).archived);self.assertTrue(CourseRecord.objects.filter(pk=row['id']).exists())
        snapshot.refresh_from_db();self.assertEqual(snapshot.content_hash,digest);self.assertEqual(len(snapshot.payload['courses']),1)
        self.assertEqual(self.client.get(f'/api/v1/studies/{self.study.pk}/records/').json(),[])
        self.assertEqual(self.select('courses',row).status_code,201)
        self.assertEqual(self.study.courses.get().pk,target.pk)
    def test_required_evidence_cannot_be_unselected_while_cited(self):
        from backend.apps.evidence.models import EvidenceLink
        asset,version=self.accepted_evidence();row={'id':str(asset.pk),'revision':1};self.review('evidence',row);self.select('evidence',row)
        link=self.study.record_links.get();copy=self.study.evidence.get().current_version
        EvidenceLink.objects.create(study=self.study,indicator_id='I1',requirement_id='R1',evidence_version=copy)
        self.study.refresh_from_db();response=self.client.delete(f'/api/v1/studies/{self.study.pk}/records/{link.pk}/',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,400);self.assertTrue(self.study.evidence.exists())
    def test_comparison_uses_reviewed_source_versions_and_does_not_mutate_study(self):
        row=self.review('courses',self.create_course());self.select('courses',row);link=self.study.record_links.get()
        updated=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'Reviewed new title'},HTTP_IF_MATCH='1')
        self.review('courses',updated.json());self.study.refresh_from_db();revision=self.study.revision
        response=self.client.get(f'/api/v1/studies/{self.study.pk}/records/{link.pk}/?revision=2')
        self.assertEqual(response.status_code,200,response.data);self.assertIn({'field':'title','before':'Synthetic offering','after':'Reviewed new title'},response.json()['changes'])
        self.study.refresh_from_db();self.assertEqual(self.study.revision,revision)
    def test_user_cannot_archive_original_through_regular_patch(self):
        row=self.create_course();response=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'archived':True},HTTP_IF_MATCH='1');self.assertEqual(response.status_code,200,response.data);self.assertFalse(CourseRecord.objects.get(pk=row['id']).archived)
    def test_course_with_dataset_reference_cannot_be_unselected(self):
        from backend.apps.academics.models import AcademicDataset
        row=self.review('courses',self.create_course());self.select('courses',row);link=self.study.record_links.get()
        AcademicDataset.objects.create(study=self.study,kind='curriculum_mapping',code='M1',title='Synthetic mapping',period='2026',payload={'course_id':str(link.target_id)},created_by=self.author)
        self.study.refresh_from_db();response=self.client.delete(f'/api/v1/studies/{self.study.pk}/records/{link.pk}/',HTTP_IF_MATCH=str(self.study.revision));self.assertEqual(response.status_code,400)
        self.assertTrue(self.study.courses.exists())

class GeneratedEvidenceTests(WorkflowFixture):
    def completed_job(self):
        row=self.create_course()
        with patch('backend.apps.publishing.tasks.dispatch_export'):
            response=self.client.post('/api/v1/exports/',{'workspace_id':str(self.workspace.pk),'scope':'course','course_id':row['id'],'kind':'course-spec','format':'docx'},format='json')
        self.assertEqual(response.status_code,202,response.data)
        job=ExportJob.objects.get(pk=response.json()['id']);raw,_,_=build_artifact(job)
        job.artifact.save('synthetic.docx',ContentFile(raw),save=False);job.filename='synthetic.docx';job.artifact_sha256=hashlib.sha256(raw).hexdigest();job.artifact_size=len(raw);job.status='succeeded';job.save()
        return job
    def test_generated_evidence_is_idempotent_quarantined_unreviewed_and_tracks_snapshot(self):
        job=self.completed_job();url=f'/api/v1/exports/{job.pk}/evidence/'
        with patch('backend.apps.evidence.tasks.dispatch_scan'):
            first=self.client.post(url,{});second=self.client.post(url,{})
        self.assertEqual(first.status_code,201,first.data);self.assertEqual(first.json()['evidence_id'],second.json()['evidence_id'])
        asset=Evidence.objects.get(pk=first.json()['evidence_id']);self.assertEqual(asset.workspace_id,self.workspace.pk);self.assertIsNone(asset.approved_revision);self.assertEqual(asset.current_version.scan_status,'pending');self.assertEqual(asset.current_version.sha256,job.artifact_sha256)
        self.assertEqual(first.json()['source']['snapshot_hash'],job.record_snapshot.content_hash)
        self.assertEqual(GeneratedEvidence.objects.count(),1)
        self.assertEqual(RecordRevision.objects.get(resource='evidence',record_id=asset.pk).payload['generated_source']['export_job'],str(job.pk))
        version=asset.current_version;version.scan_status='accepted';version.save(update_fields=['scan_status'])
        row=self.review('evidence',{'id':str(asset.pk),'revision':asset.revision})
        selected=self.select('evidence',row);self.assertEqual(selected.status_code,201,selected.data)
        snapshot=build_snapshot(self.study,self.author)
        self.assertEqual(snapshot.payload['evidence'][0]['generated_source']['export_job'],str(job.pk))
    def test_corrupt_artifact_cannot_be_registered(self):
        job=self.completed_job()
        with job.artifact.open('wb') as stream:stream.write(b'Corrupt')
        response=self.client.post(f'/api/v1/exports/{job.pk}/evidence/',{})
        self.assertEqual(response.status_code,400);self.assertFalse(GeneratedEvidence.objects.exists())
    def test_generated_registration_requires_write_scope(self):
        job=self.completed_job();self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.post(f'/api/v1/exports/{job.pk}/evidence/',{}).status_code,403)
        self.client.force_authenticate(self.outsider);self.assertEqual(self.client.post(f'/api/v1/exports/{job.pk}/evidence/',{}).status_code,404)
    def test_pending_job_cannot_be_saved_as_evidence(self):
        job=self.completed_job();job.status='queued';job.save()
        self.assertEqual(self.client.post(f'/api/v1/exports/{job.pk}/evidence/',{}).status_code,400)
    def test_original_author_is_not_offered_their_own_record_for_review(self):
        from backend.apps.organizations.models import Membership
        Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='reviewer')
        row=self.create_course();self.assertFalse(row['permissions']['approve'])
        self.client.force_authenticate(self.reviewer)
        response=self.client.get(f'/api/v1/courses/{row["id"]}/');self.assertTrue(response.json()['permissions']['approve'])

class AcademicPeriodNormalizationTests(WorkflowFixture):
    def test_collection_matches_equivalent_legacy_year_spelling_without_rewriting_frozen_plan(self):
        from .models import StudyCollectionPlan,CollectionPlanConfirmation
        from .collection import collection_readiness
        workspace=RecordWorkspace.objects.create(faculty=self.faculty,program=self.program,academic_year='2026/2027',semester='fall',created_by=self.author)
        row=self.review('courses',self.create_course(workspace));selected=self.select('courses',row);self.assertEqual(selected.status_code,201,selected.data)
        rule={'key':'legacy-period','title':'Synthetic legacy period','resource':'courses','dataset_kind':'','codes':['SYN101'],'periods':[{'academic_year':'2026–2027','semester':'fall'}],'minimum':1,'standard_id':'','program':str(self.program.pk),'course_stage':'specification'}
        plan=StudyCollectionPlan.objects.create(study=self.study,number=1,rules=[rule],rationale='Synthetic historical plan with an equivalent academic-year spelling.',created_by=self.author)
        CollectionPlanConfirmation.objects.create(plan=plan,comment='Synthetic independent confirmation.',created_by=self.reviewer)
        frozen=json.dumps(plan.rules,ensure_ascii=False,sort_keys=True)
        readiness=collection_readiness(self.study);self.assertTrue(readiness['ready'],readiness);self.assertEqual(readiness['results'][0]['matched_count'],1)
        plan.refresh_from_db();self.assertEqual(json.dumps(plan.rules,ensure_ascii=False,sort_keys=True),frozen)
    def test_new_collection_periods_are_canonical_and_equivalent_duplicates_are_rejected(self):
        from .collection import PeriodInput,CollectionRuleInput
        from rest_framework.exceptions import ValidationError
        value=PeriodInput(data={'academic_year':'2026 – 2027','semester':'fall'});self.assertTrue(value.is_valid(),value.errors);self.assertEqual(value.validated_data['academic_year'],'2026/2027')
        rule={'key':'duplicate-period','title':'Synthetic duplicate period','resource':'courses','codes':['SYN101'],'periods':[{'academic_year':'2026–2027','semester':'fall'},{'academic_year':'2026/2027','semester':'fall'}]}
        serializer=CollectionRuleInput(data=rule);self.assertFalse(serializer.is_valid());self.assertIn('unique',str(serializer.errors))
