"""The UI and server must agree on the same synthetic milestone cases."""
import copy
import json
from pathlib import Path
import pytest
from fastapi import HTTPException
from backend.models.course_data import FullCourseData
from backend.generators.common import enforce_valid

FIXTURE = json.loads((Path(__file__).resolve().parents[2]/'sample-data/course-validation-cases.json').read_text())


@pytest.mark.parametrize('case', FIXTURE['cases'], ids=lambda c: c['id'])
def test_shared_course_validation_contract(case):
    data = copy.deepcopy(FIXTURE['base'])
    for patch in case['patches']:
        cursor = data
        for part in patch['path'][:-1]:
            cursor = cursor[part]
        key = patch['path'][-1]
        if isinstance(cursor, list) and isinstance(key, int):
            while len(cursor) <= key:
                cursor.append(None)
        cursor[key] = patch['value']
    parsed = FullCourseData.model_validate(data)
    try:
        enforce_valid(parsed, case['document'])
        blocked = False
    except HTTPException:
        blocked = True
    assert blocked == case['blocked']
