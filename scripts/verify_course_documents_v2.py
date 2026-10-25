"""Generate synthetic v2 course artifacts; never reads or edits university records.

Run with --pdf in the existing converter image using a read-only source mount and
a writable output directory. Conversion is local and headless; no browser opens.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.models.course_data import FullCourseData
from backend.documents.course import GENERATORS
from backend.documents.pdf import convert_to_pdf
from backend.generators.common import DEFAULT_LOGO_PATH, enforce_valid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pdf', action='store_true')
    parser.add_argument('--rtl', action='store_true', help='Include synthetic Arabic course/outcome data in the supplied layouts')
    parser.add_argument('--output', type=Path, default=ROOT/'var/verification/course-v2')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    payload = json.loads((ROOT/'sample-data/full-app-test.json').read_text())
    payload.update(version='2', policy={'profile': 'flexible', 'reference': 'SYNTHETIC POLICY', 'cognitive_levels': ['Apply']})
    payload['course_info'].update(course_name='SYNTHETIC COURSE WORKFLOW VERIFICATION', course_code='SYN-V2')
    for i, row in enumerate(payload['clos']):
        row['id'] = f'clo-{i+1}'
    for i, row in enumerate(payload['schedule']):
        row['id'] = f'topic-{i+1}'
    payload['clos'].append({'id': 'clo-extra', 'clo_code': 'EXTRA', 'clo_text': 'Synthetic additional outcome beyond the legacy slots.'})
    payload['schedule'].append({'id': 'topic-extra', 'week': 16, 'topic': 'Synthetic additional week beyond the legacy slots.'})
    payload['assessments'] = [{'key': 'project', 'id': 'project', 'label': 'Synthetic project examination', 'percentage': '100', 'category': 'coursework', 'max_marks': '50', 'marks': '50', 'clo_ids': ['clo-1']}]
    payload['course_report']['assessments'] = [{'key': 'project', 'label': 'Synthetic project examination', 'questions': '2', 'clo_indexes': [0]}]
    payload['course_matrix'][0]['clo_ids'] = ['clo-1']
    payload['clos'][0]['plo_links'] = [{'code': 'P1', 'text': 'Synthetic first program outcome'}, {'code': 'P2', 'text': 'Synthetic second program outcome'}]
    payload['examinations'] = [{'id': 'exam-1', 'assessment_key': 'project', 'title': 'SYNTHETIC EXAMINATION ONLY', 'date': '2026-12-01', 'duration_minutes': '60', 'policy_reference': 'SYNTHETIC POLICY', 'questions': [{'id': f'q-{i}', 'identifier': f'Q{i}', 'topic_id': 'topic-1', 'clo_ids': ['clo-1'], 'marks': str(marks), 'format': 'Problem solving', 'cognitive_level': 'Apply'} for i, marks in [(1, 20), (2, 30)]]}]
    if args.rtl:
        payload['course_info'].update(course_name='مقرر تجريبي للتحقق من عرض اللغة العربية', department='قسم تجريبي', faculty='كلية تجريبية', academic_program='برنامج تجريبي')
        payload['clos'][0]['clo_text']='يشرح الطالب مفاهيم المقرر ويطبقها في مسائل عملية.'
        payload['schedule'][0]['topic']='مقدمة تجريبية ونظرة عامة على المقرر'
    prepared = enforce_valid(FullCourseData.model_validate(payload), 'all')
    prepared.export_context = {'approved': False, 'revision': 'SYNTHETIC', 'snapshot': 'ENGINEERING-VERIFICATION-ONLY'}
    (args.output/'synthetic-course.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    result = []
    for key, (generator, _, _) in GENERATORS.items():
        docx = generator.generate(prepared, DEFAULT_LOGO_PATH.read_bytes())
        (args.output/f'{key}.docx').write_bytes(docx)
        item = {'document': key, 'docx_sha256': hashlib.sha256(docx).hexdigest()}
        if args.pdf:
            from pypdf import PdfReader
            pdf = convert_to_pdf(docx)
            (args.output/f'{key}.pdf').write_bytes(pdf)
            reader = PdfReader(io.BytesIO(pdf))
            all_text = ' '.join(' '.join(p.extract_text() or '' for p in reader.pages).split())
            assert '{{' not in all_text, f'{key}: unresolved template token'
            assert 'SYNTHETIC' in all_text, f'{key}: lost offering identity'
            if key == 'course-spec':
                assert 'Synthetic additional week' in all_text and 'Synthetic additional outcome' in all_text
            if key == 'blueprint-written':
                assert 'Q1' in all_text and 'Q2' in all_text and 'Apply' in all_text
            item.update(pages=len(reader.pages), pdf_sha256=hashlib.sha256(pdf).hexdigest())
        result.append(item)
    report = {'synthetic_only': True, 'browser_opened': False, 'arabic_sample': args.rtl, 'checks': result}
    (args.output/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
