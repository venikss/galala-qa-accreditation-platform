"""Regressions for readable academic datasets in self-study exports."""
from copy import deepcopy
from io import BytesIO

from docx import Document
from docx.oxml.ns import qn

from backend.documents.selfstudy import _dataset_table, generate_report


def visible_text(document):
    return '\n'.join([p.text for p in document.paragraphs] +
                     [cell.text for table in document.tables for row in table.rows for cell in row.cells])


def catalog_rows(document):
    return [row for table in document.tables if table.rows[0].cells[0].text == 'رمز المقرر'
            and table.rows[0].cells[1].text == 'اسم المقرر' for row in table.rows[1:]]


def test_catalog_renders_each_course_in_its_own_row_without_changing_the_source():
    courses=[{'code':f'UC{i}','title':f'University Requirement ({i})','department':'Biomedical Informatics',
              'course_type':'Compulsory','level':'','semester':'','credit_theoretical':'',
              'credit_practical':'','credit_other':'','prerequisites':''} for i in range(1,81)]
    source={'kind':'course_catalog','payload':{'edition':'2026/2027','source':'Faculty catalog','courses':courses}}
    before=deepcopy(source);document=Document();_dataset_table(document,source)
    rows=catalog_rows(document)
    assert len(rows)==80
    assert [row.cells[0].text for row in rows]==[course['code'] for course in courses]
    assert [row.cells[1].text for row in rows]==[course['title'] for course in courses]
    assert all(row.cells[2].text=='إجباري' for row in rows)
    assert all(row.cells[3].text=='—' for row in rows)
    assert not any(token in visible_text(document) for token in ("'code':", "'credit_practical':", '[{'))
    table=next(table for table in document.tables if table.rows[0].cells[0].text=='رمز المقرر')
    assert table.rows[0]._tr.trPr.find(qn('w:tblHeader')) is not None
    assert rows[0].cells[1].paragraphs[0]._p.pPr.find(qn('w:bidi')).get(qn('w:val'))=='0'
    assert source==before


def test_catalog_keeps_departments_credit_values_and_prerequisites_readable():
    document=Document()
    _dataset_table(document,{'payload':{'courses':[
        {'code':'BIO101','title':'Biology','department':'Biology','credit_theoretical':'2.5',
         'credit_practical':'0','credit_other':'','prerequisites':'CHEM100'},
        {'code':'MAT114','title':'التفاضل والتكامل','department':'Mathematics','semester':'Fall'}]}})
    assert len(catalog_rows(document))==2
    text=visible_text(document)
    for expected in ('Biology','Mathematics','2.5','CHEM100','الخريف','التفاضل والتكامل'):
        assert expected in text
    detail=next(table for table in document.tables if table.rows[0].cells[1].text=='ساعات نظرية')
    assert [cell.text for cell in detail.rows[1].cells]==['BIO101','2.5','0','CHEM100']
    assert 'ساعات أخرى' not in [cell.text for cell in detail.rows[0].cells]
    arabic=catalog_rows(document)[1].cells[1].paragraphs[0]
    assert arabic._p.pPr.find(qn('w:bidi')).get(qn('w:val'))!='0'


def test_policy_lists_and_group_weights_do_not_leak_python_objects_or_private_metadata():
    document=Document()
    _dataset_table(document,{'payload':{'reference':'Assessment policy','fractional_credits':False,
        'cognitive_levels':['Remember','Apply'],'required_examination_categories':['midterm','final_written'],
        'assessment_groups':[{'category':'project','percentage':20},{'category':'final_written','percentage':80}],
        'other':{'notes':['One','Two'],'enabled':True},'_demo':{'secret':'PRIVATE PROVENANCE'}}})
    text=visible_text(document)
    for expected in ('التذكر','التطبيق','اختبار منتصف الفصل','اختبار تحريري نهائي','مشروع','20','80','One','Two','لا'):
        assert expected in text
    assert not any(token in text for token in ("'category':",'percentage','[','{','PRIVATE PROVENANCE'))


def test_program_report_formats_reviewed_catalog_and_omits_unreviewed_records():
    dataset={'id':'catalog','kind':'course_catalog','title':'Course Catalog','period':'2026/2027',
             'revision':2,'approved_revision':2,'approved_by_id':'reviewer',
             'payload':{'courses':[{'code':'BIO101','title':'Biology'}]}}
    unreviewed={**deepcopy(dataset),'id':'draft','title':'Unreviewed catalog','approved_revision':1,
                'payload':{'courses':[{'code':'PRIVATE','title':'Unreviewed course'}]}}
    payload={'study':{'title':'Program self-study','faculty':{'name':'Computing'},'program':{'name':'Biomedical Informatics'},'profile':'full'},
             'framework':{'type':'program','standards':[]},'datasets':[dataset,unreviewed]}
    raw,_=generate_report(payload)
    document=Document(BytesIO(raw))
    assert len(catalog_rows(document))==1
    assert 'BIO101' in visible_text(document)
    assert 'PRIVATE' not in visible_text(document)
    assert 'Unreviewed course' not in visible_text(document)
