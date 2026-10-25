from backend.apps.records.demo_presentation import clean_text,clean_course

def test_visible_prefix_cleanup_preserves_latest_and_source_identifiers():
    assert clean_text('TEST ONLY — Faculty self-study')=='Faculty self-study'
    assert clean_text('TEST-P1')=='P1'
    assert clean_text('LATEST FILES/qualification.docx')=='LATEST FILES/qualification.docx'
    assert clean_text('MAT114-test-results.txt')=='MAT114-results.txt'

def test_seed_polish_preserves_authored_content_and_records_simulated_provenance():
    source={'course_info':{'course_name':'Calculus','coordinator_name':'My coordinator','course_overview':'My authored description'},'_demo':{'notice':'TEST ONLY','source':'LATEST FILES/a.docx'},'course_report':{},'resources':{'main_reference':'My actual reading list'},'sources':{},'clos':[]}
    result=clean_course(source,{},{});
    assert result['course_info']['course_overview']=='My authored description'
    assert result['resources']['main_reference']=='My actual reading list'
    assert result['_demo']['simulated'] and result['_demo']['academic_verification_required']
