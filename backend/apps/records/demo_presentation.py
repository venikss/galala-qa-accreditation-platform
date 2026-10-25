"""Readable demonstration content; simulated provenance remains in metadata."""
from copy import deepcopy
import re

ACCOUNT_NAMES={'test.qa':('qa.coordinator','Mariam','Hassan'),'test.author':('course.author','Omar','Adel'),'test.reviewer':('qa.reviewer','Nour','Ahmed'),'test.viewer':('qa.viewer','Sara','Mostafa')}

def clean_text(value):
    value=re.sub(r'\bTEST ONLY\s*[:—-]?\s*','',value,flags=re.I)
    value=re.sub(r'\bTEST REVIEW\s*[:—-]?\s*','',value,flags=re.I)
    value=re.sub(r'\bSOURCE CANDIDATE\s*[:—-]?\s*','',value,flags=re.I)
    value=re.sub(r'\bTEST-(?=[PC]\d)','',value,flags=re.I)
    value=re.sub(r'(?i)\bTEST[- ]+','',value)
    value=re.sub(r'(?i)(?<=-)test(?=[-.])','',value).replace('--','-')
    value=re.sub(r'\bTEST\b','',value,flags=re.I)
    return re.sub(r' {2,}',' ',value).strip(' —-:')

def clean_values(value,version_map=None):
    if isinstance(value,dict):return {key:({'simulated':True,'source':item.get('source',''),'academic_verification_required':True} if key=='_demo' else clean_values(item,version_map)) for key,item in value.items()}
    if isinstance(value,list):return [clean_values(item,version_map) for item in value]
    if isinstance(value,str):return (version_map or {}).get(value,clean_text(value))
    return value

def clean_course(payload,mapping,program_payloads):
    result=clean_values(deepcopy(payload),mapping)
    def placeholder(value):return bool(re.search(r'\btest\b|simulat|placeholder|synthetic',str(value),re.I))
    info=result['course_info'];title=info['course_name']
    proposed={'coordinator_name':'Omar Adel','course_overview':f'This course develops the concepts, analytical methods and applications of {title}. Students study worked examples, undertake guided practice and demonstrate their understanding through coursework and examinations.','approval_attachment':'Departmental course review record'}
    for key,value in proposed.items():
        if placeholder(payload['course_info'].get(key,'')):info[key]=value
    policy=program_payloads.get(result.get('sources',{}).get('policy_revision'))
    if policy:result['policy']=deepcopy(policy)
    for row in result.get('clos',[]):
        for link in row.get('plo_links',[]):
            if link.get('source_revision') in mapping:link['source_revision']=mapping[link['source_revision']]
    descriptions={'teaching_notes':'Lectures, worked examples and guided problem-solving activities support independent practice.','teaching_hours_notes':'Teaching hours are reconciled with the weekly teaching plan.','assessment_comment':'Assessment methods and marking criteria were reviewed against the course learning outcomes.','student_results_comment':'The results identify satisfactory performance in foundational concepts and a need for more structured practice in applied problems.','feedback_means':'End-of-semester student questionnaire','feedback_timing':'Final teaching week','satisfaction_points':'Students valued the worked examples, clear assessment criteria and timely feedback.','dissatisfaction_points':'Students requested additional practice sessions before the final examination.','instructors_reflection':'Provide earlier formative feedback and strengthen the link between guided practice and independent tasks.','course_enhancement':'Add a revision workshop and publish a structured practice set before the final examination.'}
    report=result.get('course_report',{})
    for key,text in descriptions.items():
        if placeholder(payload.get('course_report',{}).get(key,'')):report[key]=text
    for index,row in enumerate(report.get('instructors',[])):
        original=payload.get('course_report',{}).get('instructors',[])[index]
        if placeholder(original.get('name')):row.update(name='Omar Adel',specialty='Course teaching and assessment',academic_grade='Assistant Professor')
    for index,row in enumerate(result.get('timetable',[])):
        if placeholder(str(payload.get('timetable',[])[index])):row.update(room='Room A101',section='Section A',instructor='Omar Adel')
    for exam in result.get('examinations',[]):
        exam['policy_reference']=result.get('policy',{}).get('reference',exam.get('policy_reference',''))
        for ref in exam.get('evidence',[]):
            if ref.get('version_id') in mapping:ref['version_id']=mapping[ref['version_id']]
    resources=result.get('resources',{})
    replacements=dict(main_reference=f'Course handbook and reading list for {title}',other_references='Departmental teaching materials and worked examples',electronic_sources='University digital library',learning_platform='Learning management system',other_resources='Guided practice sheets and tutorial notes',devices='Teaching computers and classroom presentation equipment',supplies='Whiteboards, handouts and writing materials',electronic_programs='Approved subject software',skill_labs='Departmental teaching laboratory',virtual_labs='Digital practice environment',other_facilities='Tutorial and consultation rooms')
    for key,value in replacements.items():
        if placeholder(payload.get('resources',{}).get(key,'')):resources[key]=value
    return result
