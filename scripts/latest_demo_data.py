"""Local test fixtures. Supplied curriculum facts and simulated delivery data stay separate."""
import copy
import hashlib
import json
from pathlib import Path
from docx import Document
from backend.models.course_data import FullCourseData

ROOT = Path(__file__).resolve().parents[1]
TEST_NOTICE = 'TEST ONLY: simulated teaching, outcomes, results and approvals; not an official university academic record.'


def source_extract(path):
    """Passive text only: never copies embedded objects or external relationships."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    doc = Document(path)
    lines = ['PASSIVE SOURCE TEXT EXTRACT FOR LOCAL TESTING', f'Original: {path.relative_to(ROOT)}', f'Original SHA256: {digest}', 'Original document remains unchanged; extraction is not academic verification. Figures, embedded objects, links and formatting are omitted.']
    for number, paragraph in enumerate(doc.paragraphs, 1):
        if paragraph.text.strip(): lines.append(f'[Paragraph {number}] {paragraph.text}')
    for number, table in enumerate(doc.tables, 1):
        for row_number, row in enumerate(table.rows, 1):
            lines.append(f'[Table {number}, row {row_number}] ' + ' | '.join(cell.text for cell in row.cells))
    return ('\n'.join(lines)+'\n').encode('utf-8'), digest


def test_plos(program_name):
    return [{'code':f'TEST-P{i}', 'text':f'TEST ONLY: {text} within {program_name}.'} for i,text in enumerate([
        'explain fundamental disciplinary concepts', 'apply appropriate methods to solve a defined problem',
        'evaluate results using stated evidence and criteria', 'communicate a justified solution responsibly'], 1)]


def course_payload(entry, program, pins, policy, *, detailed=False, completed=False, academic_year='2026/2027', semester='Fall'):
    original = json.loads((ROOT/'sample-data/full-app-test.json').read_text()) if detailed else {'course_info':{}}
    p = copy.deepcopy(original)
    p.update(version='2', sources=copy.deepcopy(pins), policy=copy.deepcopy(policy))
    p['_demo'] = {'notice':TEST_NOTICE, 'source':f'LATEST FILES/{entry["source"]}', 'curriculum_facts':['course code','title','program','department','level','course type','total credits when present'], 'simulated_fields':['offering period','credit allocation','CLOs','PLOs','schedule','assessments','results','reviews']}
    info=p.setdefault('course_info',{})
    info.update(course_name=entry['course_name'], course_code=entry['course_code'], faculty=program['faculty'], department=program['department'], academic_program=program['name'], university='Galala University', academic_year=academic_year, semester=semester, academic_level=entry.get('academic_level') or '', course_type=entry.get('course_type') or '', coordinator_name='TEST Instructor', course_overview=TEST_NOTICE)
    info.update(approval_date='',approval_attachment='TEST ONLY: simulated review; no university council approval is claimed.')
    # The source gives total credits, not a verified theory/practical allocation.
    # The local demonstration allocation is explicitly declared in _demo above.
    try: credits=float(entry.get('credit_hours') or 3)
    except ValueError: credits=3
    if credits<=0: credits=3
    info.update(credit_theoretical=str(credits),credit_practical='0',credit_other='0',credit_total=str(credits))
    if not detailed:
        return FullCourseData.model_validate(p).model_dump(mode='json')
    plos=test_plos(program['name'])
    p['clos']=[{'id':f'clo-{i+1}','clo_code':f'TEST-C{i+1}','clo_text':f'TEST ONLY: {verb} the concepts and methods of {entry["course_name"]}.','po_code':plos[i]['code'],'po_text':plos[i]['text'],'plo_links':[dict(plos[i],source_revision=pins['program_revision'])]} for i,verb in enumerate(['Explain','Apply','Evaluate','Present'])]
    for index,row in enumerate(p['schedule']):
        row.update(id=f'topic-{index+1}',topic=f'TEST week {index+1}: {entry["course_name"]} — '+['fundamentals','worked examples','guided practice','review and feedback'][index%4])
    p['assessments']=[{'id':key,'key':key,'label':label,'category':key,'percentage':weight,'marks':maximum,'max_marks':maximum,'timing':timing,'clo_ids':[c['id'] for c in p['clos']]} for key,label,weight,maximum,timing in [('project','TEST Project','20','50','Week 12'),('midterm','TEST Midterm','30','30','Week 8'),('final_written','TEST Final written examination','50','100','Final period')]]
    for index,row in enumerate(p['course_matrix']):
        row.update(topic=p['schedule'][index]['topic'],clo_ids=[c['id'] for c in p['clos']],ilos={key:False for key in row.get('ilos',{})})
    for index,topic in enumerate(p['teaching_matrix']):
        topic['topic_title']=p['schedule'][index]['topic']
        for n,row in enumerate(topic['rows']): row.update(clo_index=n%4,clo_id=p['clos'][n%4]['id'])
    for index,topic in enumerate(p['assessment_topics']):
        week=int(topic.get('source_week') or index+1);topic['title']=p['schedule'][week-1]['topic']
    for topic in p['assessment_matrix']:
        week=int(topic.get('source_week') or 1);topic['topic_title']=p['schedule'][week-1]['topic']
        for n,row in enumerate(topic['rows']): row.update(clo_index=n%4,clo_id=p['clos'][n%4]['id'])
    p['blueprint_written']=[]
    p['resources']={key:'TEST ONLY — placeholder '+key.replace('_',' ') for key in p['resources']}
    p['resources'].update(main_reference=f'TEST ONLY teaching reference for {entry["course_name"]}',other_references='Supplied qualification document; see source evidence.',electronic_sources='TEST ONLY — no external source or URL is configured.')
    report=p['course_report']
    report['instructors']=[{'name':'TEST Instructor','specialty':'Test teaching demonstration','academic_grade':'TEST role','department':program['department']}]
    report['assessments']=[{'key':a['key'],'label':a['label'],'date':a['timing'],'marks':a['max_marks'],'questions':'4','clo_indexes':[0,1,2,3],'clo_ids':[c['id'] for c in p['clos']]} for a in p['assessments']]
    for key in ['teaching_notes','teaching_hours_notes','assessment_comment','student_results_comment','feedback_means','feedback_timing','satisfaction_points','dissatisfaction_points','instructors_reflection','course_enhancement']:report[key]=TEST_NOTICE
    report['dev_plan']=[{'points':'TEST practice needs','actions':'TEST additional guided exercise','methods':'TEST workshop','notes':'Synthetic follow-up; not an academic finding.'}]
    p['timetable']=[{'id':'session-1','day':'Monday','start_time':'09:00','end_time':'11:00','room':'TEST room','section':'TEST section','instructor':'TEST Instructor'}]
    if not completed:
        for key in ['students_started','students_completed','students_absent','students_passed','students_failed','feedback_count','pct_success','pct_failure','feedback_percentage']:report[key]=''
        report['grade_counts']={key:'' for key in report['grade_counts']}
    return FullCourseData.model_validate(p).model_dump(mode='json')
