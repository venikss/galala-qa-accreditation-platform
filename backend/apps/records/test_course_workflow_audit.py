"""Course workflow regressions promoted from the original 34-finding audit.
All repaired desired behaviors now run as ordinary passing tests.
No runtime services or real university records are used.
"""
import copy,json
from pathlib import Path
import pytest
from django.contrib.auth import get_user_model
from backend.apps.records.test_collection import WorkflowFixture
from backend.apps.organizations.models import Membership
from backend.apps.records.models import RecordRevision
from backend.generators.common import enforce_valid
from backend.models.course_data import FullCourseData
from fastapi import HTTPException

def sample():return json.loads((Path(__file__).resolve().parents[3]/'sample-data/full-app-test.json').read_text())

class CourseWorkflowAudit(WorkflowFixture):
    def test_creation_assigns_the_creator_without_creating_a_study(self):
        row=self.create_course();self.assertEqual(row['assigned_to'],str(self.author.pk));self.assertIsNone(row['study'])
    def test_only_eligible_users_can_be_assigned_and_the_assignment_is_visible_in_my_work(self):
        row=self.create_course();path=f'/api/v1/courses/{row["id"]}/'
        new=get_user_model().objects.create_user(username='synthetic-other-author')
        Membership.objects.create(user=new,faculty=self.faculty,program=self.program,role='author')
        self.assertEqual(self.client.patch(path,{'assigned_to':str(new.pk)},HTTP_IF_MATCH='1').status_code,400)
        self.assertEqual(self.client.post(path+'assignment/',{'assigned_to':str(new.pk),'assignment_revision':1},format='json',HTTP_IF_MATCH='1').status_code,403)
        Membership.objects.create(user=self.author,faculty=self.faculty,program=self.program,role='program_admin')
        for person in (self.viewer,self.reviewer,self.outsider):
            r=self.client.post(path+'assignment/',{'assigned_to':str(person.pk),'assignment_revision':1},format='json',HTTP_IF_MATCH='1');self.assertEqual(r.status_code,403,r.data)
        r=self.client.post(path+'assignment/',{'assigned_to':str(new.pk),'assignment_revision':1},format='json',HTTP_IF_MATCH='1');self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.json()['revision'],1)
        self.client.force_authenticate(new);self.assertEqual(self.client.get('/api/v1/courses/?mine=true').json()[0]['id'],row['id'])
    def test_viewer_cannot_create_or_edit_a_course_even_though_ui_exposes_controls(self):
        row=self.create_course();self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.post('/api/v1/courses/',{'workspace':str(self.workspace.pk),'course_code':'NEW','title':'Synthetic','payload':{}},format='json').status_code,403)
        self.assertEqual(self.client.patch(f'/api/v1/courses/{row["id"]}/',{'title':'forbidden'},HTTP_IF_MATCH='1').status_code,403)
    def test_stale_edits_are_rejected_without_overwriting_saved_content(self):
        row=self.create_course();path=f'/api/v1/courses/{row["id"]}/'
        self.assertEqual(self.client.patch(path,{'title':'Saved newer title'},HTTP_IF_MATCH='1').status_code,200)
        self.assertEqual(self.client.patch(path,{'title':'Stale title'},HTTP_IF_MATCH='1').status_code,409)
        self.assertEqual(self.client.get(path).json()['title'],'Saved newer title')
    def test_reviewed_source_selection_cannot_be_edited_in_place(self):
        row=self.review('courses',self.create_course());r=self.select('courses',row);self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.client.patch(f'/api/v1/courses/{r.json()["target_id"]}/',{'title':'Change frozen projection'},HTTP_IF_MATCH='1').status_code,400)
    def test_return_requires_feedback_and_resubmission_is_explicit(self):
        row=self.create_course();path=f'/api/v1/courses/{row["id"]}/'
        self.client.post(path+'submit-record/',{},HTTP_IF_MATCH='1');self.client.force_authenticate(self.reviewer)
        self.assertEqual(self.client.post(path+'return-record/',{'comment':''},HTTP_IF_MATCH='1').status_code,400)
        r=self.client.post(path+'return-record/',{'comment':'Correct the synthetic assessment details'},HTTP_IF_MATCH='1');self.assertEqual(r.status_code,200,r.data);self.assertEqual(r.json()['review_state'],'draft');self.assertEqual(r.json()['review_feedback'],'Correct the synthetic assessment details')
    def test_invalid_legacy_credit_draft_is_saved_but_not_ready_for_submission(self):
        row=self.create_course();payload=copy.deepcopy(row['payload']);payload['course_info']['credit_theoretical']='1.5'
        result=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'payload':payload},format='json',HTTP_IF_MATCH='1')
        self.assertEqual(result.status_code,200,result.data)
        with self.assertRaises(HTTPException):enforce_valid(FullCourseData.model_validate(result.json()['payload']),document_key='course-spec')
    def test_review_checks_only_specification_and_not_the_complete_course_package(self):
        row=self.create_course();payload=copy.deepcopy(row['payload']);payload['course_report']['students_started']=''
        r=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(r.status_code,200,r.data)
        reviewed=self.review('courses',r.json());self.assertEqual(reviewed['review_state'],'reviewed')
        with self.assertRaises(HTTPException):enforce_valid(FullCourseData.model_validate(reviewed['payload']),document_key='all')
    def test_CF31_a_course_cannot_be_saved_for_a_different_year_than_its_workspace(self):
        row=self.create_course();payload=copy.deepcopy(row['payload']);payload['course_info']['academic_year']='2099/2100'
        r=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(r.status_code,400,r.data)
        self.assertEqual(self.client.get(f'/api/v1/courses/{row["id"]}/').json()['payload']['course_info']['academic_year'],self.workspace.academic_year)
    def test_CF32_record_identity_cannot_disagree_with_the_document_identity(self):
        row=self.create_course();payload=copy.deepcopy(row['payload']);payload['course_info']['course_code']='OTHER101'
        r=self.client.patch(f'/api/v1/courses/{row["id"]}/',{'payload':payload},format='json',HTTP_IF_MATCH='1');self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(r.json()['course_code'],r.json()['payload']['course_info']['course_code'])

def test_CF10_server_blocks_impossible_student_counts_in_course_report():
    p=sample();p['course_report'].update(students_started='10',students_completed='12',students_passed='13',feedback_count='30')
    with pytest.raises(HTTPException):enforce_valid(FullCourseData.model_validate(p),document_key='course-report')

def test_CF13_server_blocks_negative_assessment_percentages():
    p=sample();p['assessments'][0]['percentage']='-10';next(r for r in p['assessments'] if r['key']=='assignments')['percentage']='60'
    # Force every remaining nonfixed entry to zero to keep the overall split 10/40/50.
    for row in p['assessments']:
        if row['key'] not in ('exam1','midterm','final_written','assignments'):row['percentage']='0'
    with pytest.raises(HTTPException):enforce_valid(FullCourseData.model_validate(p),document_key='course-spec')

def test_CF16_server_blocks_out_of_range_schedule_hours():
    p=sample();p['schedule'][0]['total_weekly_hours']='50'
    with pytest.raises(HTTPException):enforce_valid(FullCourseData.model_validate(p),document_key='course-spec')

def test_CF15_server_blocks_duplicate_clo_codes():
    p=sample();p['clos'][1]=dict(p['clos'][0]);p['clos'][1]['clo_text']='A second meaning with the same code'
    with pytest.raises(HTTPException):enforce_valid(FullCourseData.model_validate(p),document_key='course-spec')

def test_CF09_server_blocks_a_blueprint_with_lectures_but_no_exam_marks():
    p=sample()
    for topic in p['blueprint_written']:
        for row in topic['rows']:row['marks']={'m':'','q':'','f':''}
    p['blueprint_written'][0]['rows'][0]['clo_index']=0;p['blueprint_written'][0]['rows'][0]['num_lectures']='2'
    with pytest.raises(HTTPException):enforce_valid(FullCourseData.model_validate(p),document_key='blueprint-written')

def test_CF34_server_blocks_mappings_under_unselected_assessment_topics():
    p=sample()
    for topic in p['assessment_topics']:topic.update(source_week=None,title='')
    p['assessment_topics'][0].update(source_week=1,title='Selected named topic')
    for topic in p['assessment_matrix']:
        for row in topic['rows']:
            row['clo_index']=None
            row['values']={key:'' for key in row['values']}
    p['assessment_matrix'][1]['rows'][0]['clo_index']=0
    p['assessment_matrix'][1]['rows'][0]['values']['mcq']='1'
    with pytest.raises(HTTPException):enforce_valid(FullCourseData.model_validate(p),document_key='assessment-matrix')
