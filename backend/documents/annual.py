"""Structured annual program review; explicitly a working layout until accepted."""
from io import BytesIO
from decimal import Decimal
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from backend.apps.academics.datasets import ProgramReport
from backend.documents.program import table
from backend.documents.contents import add_contents,populate_contents

def annual_report(payload,record,approved=False):
    data=ProgramReport.model_validate(record['payload']).model_dump(mode='json');ar=data['report_language']=='ar'
    def label(en,arabic):return arabic if ar else en
    document=Document();section=document.sections[0];section.page_width,section.page_height=Mm(210),Mm(297)
    section.left_margin=section.right_margin=Mm(20);section.top_margin=section.bottom_margin=Mm(18)
    for name in ('Normal','Title','Heading 1','Heading 2'):
        style=document.styles[name];style.font.name='Times New Roman';style.font.size=Pt(12 if name=='Normal' else 14);style.font.color.rgb=RGBColor(0,0,0)
    document.styles['Normal'].paragraph_format.space_after=Pt(6)
    for border in document.styles.element.xpath('.//w:pBdr'):
        border.getparent().remove(border)
    from backend.documents.selfstudy import _page_footer,_rtl
    _page_footer(document)
    def p(text,style=None):
        value=document.add_paragraph(str(text or label('Not recorded','لم يسجل')),style)
        if ar:_rtl(value)
        return value
    def heading(en,arabic):return p(label(en,arabic),'Heading 1')
    def grid(headers,rows):
        if not rows:p(label('No matching reviewed records were selected for this reporting period.','لم تُختر سجلات مراجعة مطابقة لفترة التقرير.'));return
        # Annual tables use the portrait page width, separate from specification grids.
        result=table(document,headers,[[label('Not recorded','لم يسجل') if value is None or value=='' else value for value in row] for row in rows]);width=170/len(headers)
        for column in result.columns:column.width=Mm(width)
        for row in result.rows:
            for cell in row.cells:
                cell.width=Mm(width)
                if ar:
                    for paragraph in cell.paragraphs:_rtl(paragraph)
        if ar:
            from docx.oxml import OxmlElement
            result._tbl.tblPr.append(OxmlElement('w:bidiVisual'))
    p(label('Annual Program Report','التقرير السنوي للبرنامج'),'Title');p(payload['study']['program']['name']);p(record['period'])
    p(label('Approved study snapshot' if approved else 'Unapproved draft','نسخة الدراسة المعتمدة' if approved else 'مسودة غير معتمدة'))
    p(label('Working report layout requiring university academic acceptance','تنسيق عمل للتقرير يتطلب قبول المسؤول الأكاديمي بالجامعة'))
    add_contents(document,rtl=ar)
    heading('1 Report context and accountability','١ سياق التقرير والمسؤولية')
    grid([label('Item','البند'),label('Recorded value','القيمة المسجلة')],[(label('Faculty','الكلية'),payload['study']['faculty']['name']),(label('Program','البرنامج'),payload['study']['program']['name']),(label('Reporting period','فترة التقرير'),record['period']),(label('Program coordinator','منسق البرنامج'),data['coordinator']),(label('Council decision date','تاريخ قرار المجلس'),data['approval_date']),(label('Council decision reference','مرجع قرار المجلس'),data['approving_council']),(label('Source and method','المصدر والمنهج'),data['source'])])
    heading('2 Annual analysis','٢ التحليل السنوي');p(data['analysis'])
    reviewed=lambda row:row.get('approved_by_id') and row.get('approved_revision')==row.get('revision')
    datasets=[r for r in payload.get('datasets',[]) if r.get('period')==record['period'] and reviewed(r)]
    heading('3 Course delivery and assessment review','٣ مراجعة تنفيذ المقررات والتقييم');p(data['delivery_review']);p(data['assessment_review'])
    courses=[r for r in payload.get('courses',[]) if reviewed(r) and r.get('payload',{}).get('course_info',{}).get('academic_year')==record['period']]
    grid([label('Code','الرمز'),label('Course','المقرر'),label('Semester','الفصل'),label('Revision','الإصدار')],[(r['course_code'],r['title'],r.get('payload',{}).get('course_info',{}).get('semester',''),r['revision']) for r in courses])
    heading('4 Student progression and graduate outcomes','٤ تقدم الطلاب ونتائج الخريجين')
    for row in [r for r in datasets if r['kind']=='students']:
        values=row['payload'];p(row['title'],'Heading 2');p(values['boundary_definition'])
        grid([label('Measure','المقياس'),label('Count','العدد')],[(label('Admitted','المقبولون'),values['admitted']),(label('Enrolled','المقيدون'),values['enrolled']),(label('Progressed','المنتقلون'),values['progressed']),(label('Completed','الخريجون'),values['completed']),(label('Withdrew','المنسحبون'),values['withdrew']),(label('Graduates surveyed','الخريجون المستطلعون'),values['surveyed_graduates']),(label('Employed graduates','الخريجون العاملون'),values['employed'])]);p(values['source'])
    if not any(r['kind']=='students' for r in datasets):p(label('No matching reviewed student aggregate was selected.','لم تُختر بيانات طلاب مجمعة ومراجعة مطابقة.'))
    heading('5 Learning outcomes and curriculum review','٥ مراجعة نواتج التعلم والخطة الدراسية');p(data['curriculum_review'])
    results=[r for r in payload.get('academic_summary',{}).get('results',[]) if r.get('period')==record['period']]
    grid([label('Outcome','المخرج'),label('Cohort','الفوج'),label('Method','المنهج'),label('Result percent','النسبة')],[(r['plo_code'],r['cohort'],r['method_version'],r['percentage']) for r in results])
    p(label('Attainment values are weighted assessment observations, not counts of unique students.','نتائج التحقق تمثل ملاحظات تقييم موزونة ولا تمثل أعداد طلاب فريدين.'))
    heading('6 Performance indicators','٦ مؤشرات الأداء')
    kpis=[r for r in payload.get('kpis',[]) if r.get('period')==record['period'] and reviewed(r)]
    grid([label('Indicator','المؤشر'),label('Target','المستهدف'),label('Actual','الفعلي'),label('Source','المصدر')],[(r['title'],r.get('target'),r.get('actual'),r.get('source','')) for r in kpis])
    heading('7 Stakeholder feedback','٧ آراء أصحاب المصلحة');p(data['stakeholder_review'])
    surveys=[r for r in payload.get('surveys',[]) if r.get('period')==record['period'] and reviewed(r)]
    for survey in surveys:
        p(survey['title'],'Heading 2');grid([label('Audience','الفئة'),label('Invited','المدعوون'),label('Responses','الاستجابات')],[(survey['audience'],survey['invited'],survey['responses'])]);p(survey.get('findings'));p(survey.get('limitations'));p(survey.get('follow_up'))
    if not surveys:p(label('No matching reviewed survey was selected.','لم يُختر استطلاع مراجع ومطابق.'))
    heading('8 Previous improvement actions','٨ متابعة إجراءات التحسين السابقة');p(data['previous_actions_review'])
    heading('9 Strengths and gaps','٩ نقاط القوة والفجوات');p(label('Strengths','نقاط القوة'),'Heading 2');p(data['strengths']);p(label('Gaps','الفجوات'),'Heading 2');p(data['weaknesses'])
    heading('10 Improvement plan and recommendations','١٠ خطة التحسين والتوصيات');p(data['follow_up']);p(data['recommendations'])
    heading('11 Record provenance','١١ مصادر السجلات')
    grid([label('Code','الرمز'),label('Title','العنوان'),label('Period','الفترة'),label('Revision','الإصدار')],[(r.get('code',''),r['title'],r['period'],r['revision']) for r in datasets])
    p(label('Only reviewed records with an exact matching reporting period are summarized. Cohorts and methods are kept separate.','تُلخص السجلات المراجعة ذات فترة التقرير المطابقة فقط مع الفصل بين الأفواج ومناهج القياس.'))
    populate_contents(document,rtl=ar);out=BytesIO();document.save(out)
    return out.getvalue(),{'id':'program-working-layout/v2','max_pages':None,'standard_narrative_max_pages':{},'status':'structured_working_layout_requires_university_template_acceptance','document_language':data['report_language']}
