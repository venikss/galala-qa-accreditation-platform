"""Academic consistency and retained-template regressions for version two."""
import copy
import io
import json
from pathlib import Path

import pytest
from docx import Document
from fastapi import HTTPException

from backend.models.course_data import FullCourseData
from backend.generators.common import enforce_valid, finalized_data
from backend.generators import course_spec, course_report, course_matrix, blueprint_written


def payload():
    p = json.loads((Path(__file__).resolve().parents[2] / 'sample-data/full-app-test.json').read_text())
    p['version'] = '2'
    p['policy'] = {'profile': 'flexible', 'cognitive_levels': ['Apply'], 'reference': 'SYNTHETIC POLICY'}
    for i, clo in enumerate(p['clos']):
        clo['id'] = f'clo-{i+1}'
    for i, topic in enumerate(p['schedule']):
        topic['id'] = f'topic-{i+1}'
    p['assessments'] = [{'id': 'project', 'key': 'project', 'label': 'Synthetic project', 'category': 'coursework', 'percentage': '100', 'max_marks': '50', 'marks': '50', 'clo_ids': ['clo-1']}]
    p['course_report']['assessments'] = [{'key': 'project', 'label': 'Synthetic project', 'clo_indexes': [0], 'questions': '2'}]
    p['examinations'] = [{'id': 'exam-1', 'title': 'Synthetic project examination', 'assessment_key': 'project', 'date': '2026-12-01', 'duration_minutes': '60', 'policy_reference': 'SYNTHETIC POLICY', 'questions': [{'id': 'q-1', 'identifier': 'Q1', 'topic_id': 'topic-1', 'clo_ids': ['clo-1'], 'marks': '50', 'format': 'Problem solving', 'cognitive_level': 'Apply'}]}]
    return p


def text(raw):
    doc = Document(io.BytesIO(raw))
    return '\n'.join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])


def test_v2_keeps_more_outcomes_weeks_and_activities_without_truncation():
    p = payload()
    p['clos'].append({'id': 'clo-extra', 'clo_code': 'EXTRA', 'clo_text': 'Last extra outcome'})
    p['schedule'].append({'id': 'topic-extra', 'week': 16, 'topic': 'Last extra topic'})
    for i in range(12):
        p['assessments'].append({'key': f'optional-{i}', 'label': f'Optional {i}', 'percentage': '0', 'max_marks': '10'})
    data = enforce_valid(FullCourseData.model_validate(p), 'course-spec')
    assert len(data.clos) == 14 and len(data.schedule) == 16 and len(data.assessments) == 13
    rendered = text(course_spec.generate(data))
    assert 'Last extra outcome' in rendered and 'Last extra topic' in rendered and 'Optional 11' in rendered
    assert 'Synthetic project' in rendered


def test_v2_raw_maximum_is_not_overwritten_by_course_weight():
    p = payload()
    data = enforce_valid(FullCourseData.model_validate(p), 'course-spec')
    assert data.assessments[0].max_marks == '50' and data.assessments[0].percentage == '100'
    assert data.course_report.assessments[0].marks == '50'
    rendered = text(course_report.generate(data))
    assert 'Synthetic project' in rendered and '{{' not in rendered


def test_v2_blueprint_renders_question_cognitive_level_and_all_marks():
    p = payload()
    p['examinations'][0]['questions'] *= 2
    p['examinations'][0]['questions'] = [copy.deepcopy(q) for q in p['examinations'][0]['questions']]
    p['examinations'][0]['questions'][0].update(id='q1', identifier='Q1', marks='20')
    p['examinations'][0]['questions'][1].update(id='q2', identifier='Q2', marks='30')
    rendered = text(blueprint_written.generate(FullCourseData.model_validate(p)))
    assert 'Q1' in rendered and 'Q2' in rendered and 'Apply' in rendered and 'Total question marks: 50' in rendered


def test_v2_clo_matrix_and_multiple_plos_remain_explicit():
    p = payload()
    p['clos'][0]['plo_links'] = [{'code': 'P1', 'text': 'First official outcome'}, {'code': 'P2', 'text': 'Second official outcome'}]
    p['course_matrix'][0]['clo_ids'] = ['clo-1']
    rendered = text(course_matrix.generate(FullCourseData.model_validate(p)))
    assert 'Derived PLOs' in rendered and 'P1; P2' in rendered
    assert 'First official outcome' in text(course_spec.generate(FullCourseData.model_validate(p)))
    assert 'Second official outcome' in text(course_spec.generate(FullCourseData.model_validate(p)))


@pytest.mark.parametrize('value', ['-1', 'NaN', 'Infinity', 'not a number', '101'])
def test_invalid_individual_weight_cannot_hide_behind_a_total(value):
    p = payload()
    p['assessments'][0]['percentage'] = value
    with pytest.raises(HTTPException):
        enforce_valid(FullCourseData.model_validate(p), 'course-spec')


def test_drafts_keep_invalid_credits_but_submission_rejects_them():
    p = payload()
    p['course_info']['credit_theoretical'] = '2.5'
    parsed = FullCourseData.model_validate(p)
    assert parsed.course_info.credit_theoretical == '2.5'
    with pytest.raises(HTTPException):
        enforce_valid(parsed, 'course-spec')


def test_no_results_means_no_invented_failure_rate():
    p = payload()
    p['course_report'] = {}
    report = finalized_data(FullCourseData.model_validate(p)).course_report
    assert report.pct_failure == '' and report.pct_success == ''


def test_zero_enrollment_report_requires_reason_and_consistent_counts():
    p = payload()
    p['course_report'] = {'delivery_status': 'zero_enrollment', 'not_applicable_reason': 'Synthetic no enrollment'}
    enforce_valid(FullCourseData.model_validate(p), 'course-report')
    p['course_report']['students_started'] = '1'
    with pytest.raises(HTTPException):
        enforce_valid(FullCourseData.model_validate(p), 'course-report')


def test_empty_blueprint_upload_cannot_replace_structured_alignment():
    p = payload()
    p['examinations'][0]['questions'] = []
    p['_supporting_evidence'] = {'blueprint_written': [{'version_id': 'synthetic-upload'}]}
    with pytest.raises(HTTPException):
        enforce_valid(FullCourseData.model_validate(p), 'blueprint-written')


def test_reordering_clos_preserves_matrix_identity_and_report_links():
    data = FullCourseData.model_validate(payload())
    stable = data.teaching_matrix[0].rows[0].clo_id
    body = data.model_dump()
    body['clos'] = list(reversed(body['clos']))
    moved = FullCourseData.model_validate(body)
    linked = moved.teaching_matrix[0].rows[0]
    assert linked.clo_id == stable
    assert moved.clos[linked.clo_index].id == stable
    assert moved.course_report.assessments[0].clo_ids == ['clo-1']


def test_removed_clo_keeps_unresolved_identity_instead_of_rebinding_to_slot():
    data = FullCourseData.model_validate(payload())
    body = data.model_dump()
    body['clos'][0].update(id='new-definition', clo_code='NEW', clo_text='A different meaning')
    body['examinations'] = []
    data = FullCourseData.model_validate(body)
    linked = data.teaching_matrix[0].rows[0]
    assert linked.clo_index is None and linked.clo_id == 'clo-1'
    with pytest.raises(HTTPException):
        enforce_valid(data, 'teaching-matrix')


def test_export_documents_show_snapshot_status_and_semester_schedule():
    from backend.generators.semester_schedule import generate
    data = FullCourseData.model_validate(payload())
    data.export_context = {'approved': False, 'revision': 3, 'snapshot': 'synthetic-snapshot'}
    data.timetable = [{'id': 'session-1', 'day': 'Monday', 'start_time': '09:00', 'end_time': '11:00', 'room': 'Synthetic room', 'section': 'S1', 'instructor': 'Synthetic instructor'}]
    rendered = text(generate(data))
    assert 'Semester Schedule' in rendered and 'Monday' in rendered and 'Synthetic room' in rendered
    assert 'DRAFT - NOT AN APPROVED COURSE FILE' in rendered and 'synthetic-snapshot' in rendered


def test_template_cleanup_trims_empty_tail_but_retains_table_separators():
    from backend.generators.ooxml_helpers import simplify_template_document
    from docx.oxml.ns import qn
    document = Document()
    document.add_table(rows=1, cols=1).cell(0, 0).text = 'First table'
    separator = document.add_paragraph('')
    document.add_table(rows=1, cols=1).cell(0, 0).text = 'Second table'
    document.add_paragraph('')
    document.add_paragraph('')
    simplify_template_document(document, logo_bytes=b'', title='Synthetic', metadata_lines=[])
    assert separator._p.getprevious().tag == qn('w:tbl')
    assert separator._p.getnext().tag == qn('w:tbl')
    assert list(document._element.body)[-2].tag == qn('w:tbl')
    buffer = io.BytesIO()
    document.save(buffer)
    assert len(Document(io.BytesIO(buffer.getvalue())).tables) == 2
