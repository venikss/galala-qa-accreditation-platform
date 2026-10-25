import hashlib
from pathlib import Path
import pytest
from django.core.management import call_command, CommandError
from scripts.build_catalogs import build_catalogs
from scripts.latest_demo_data import course_payload, source_extract
from backend.generators.common import enforce_valid
from backend.models.course_data import FullCourseData

ROOT=Path(__file__).resolve().parents[2]


def test_latest_catalog_does_not_use_supplemental_pdf_data():
    catalog=build_catalogs(include_supplemental=False)
    assert len(catalog['programs'])==7
    assert catalog['supplementalSources']==[]
    assert all(p.startswith('LATEST FILES/') for p in catalog['sources'])
    assert next(c for c in catalog['courses'] if c['program_id']=='aie' and c['course_code']=='MAT114')['course_name']=='Analytical Geometry & Calculus I'


def test_passive_source_extract_preserves_text_and_original_hash():
    path=ROOT/'LATEST FILES/Full Qualification Description of Artificial Intelligence Engineering Program (AIE).docx'
    raw,digest=source_extract(path)
    assert digest==hashlib.sha256(path.read_bytes()).hexdigest()
    text=raw.decode('utf-8')
    assert 'NATIONAL ACADEMIC REFERENCE STANDARDS' in text
    assert '[Table 1, row 1]' in text and digest in text
    assert not raw.startswith(b'PK')


def test_demo_course_uses_explicit_test_plos_and_valid_planning_links():
    catalog=build_catalogs(include_supplemental=False);program=catalog['programs'][0]
    entry=next(c for c in catalog['courses'] if c['program_id']==program['id'] and c['course_code']=='MAT114')
    policy={'profile':'flexible','reference':'TEST ONLY','credit_maximum':100,'fractional_credits':True,'max_weekly_hours':168,'cognitive_levels':['Apply'],'assessment_groups':[{'category':'project','percentage':20},{'category':'midterm','percentage':30},{'category':'final_written','percentage':50}]}
    payload=course_payload(entry,program,{'program_revision':'test-program'},policy,detailed=True,completed=True)
    clos=[c for c in payload['clos'] if c.get('clo_text')]
    assert len(clos)==4 and all(c['po_code'].startswith('TEST-P') for c in clos)
    assert all(c['clo_text'].startswith('TEST ONLY') for c in clos)
    assert all('AI history' not in row['topic'] for row in payload['schedule'])
    assert not any('scikit-learn' in str(value) or 'Russell' in str(value) for value in payload['resources'].values())
    enforce_valid(FullCourseData.model_validate(payload),'course-spec')


def test_reset_requires_explicit_flag_and_refuses_nonlocal_runtime():
    with pytest.raises(CommandError,match='Explicit'):call_command('reset_local_demo')
    with pytest.raises(CommandError,match='restricted'):call_command('reset_local_demo',confirm_local_reset=True)
