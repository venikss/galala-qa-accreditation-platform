"""Program specification sections aligned to the supplied 2025-form PDF references."""
from io import BytesIO
from decimal import Decimal
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from backend.documents.errors import DocumentError
from backend.documents.registry import source_registry
from backend.apps.academics.datasets import ProgramSpecification,QualificationDescription


def source_for(payload,key):
    live=next((r for r in source_registry() if r['id']==key),None)
    frozen=next((r for r in payload.get('template_registry',[]) if r['id']==key),None)
    if not live or not live['available']:raise DocumentError('template_unavailable','The selected supplied program reference is unavailable.')
    if not frozen or frozen['sha256']!=live['sha256']:raise DocumentError('template_integrity_failed','The program reference differs from the source frozen with this study.')
    return live

def select_dataset(payload,kind,dataset_id=None):
    key={'program-specification':'program_specification','program-report':'program_report','qualification-description':'qualification_description'}[kind]
    rows=[r for r in payload.get('datasets',[]) if r.get('kind')==key and (not dataset_id or str(r['id'])==str(dataset_id))]
    if not payload['study'].get('program') or len(rows)!=1:raise DocumentError('program_data_missing','Select exactly one matching program record and reporting period for this export.')
    return rows[0]

def table(document,headers,rows):
    result=document.add_table(rows=1,cols=len(headers));result.style='Table Grid'
    trpr=result.rows[0]._tr.get_or_add_trPr();trpr.append(OxmlElement('w:tblHeader'))
    for cell,value in zip(result.rows[0].cells,headers):
        cell.text=str(value)
        for run in cell.paragraphs[0].runs:run.bold=True
    for values in rows:
        for cell,value in zip(result.add_row().cells,values):cell.text=str(value if value is not None else '')
    widths={('Item','Value'):[70,187],('Program outcome','Description'):[35,222],
        ('Course code','Course title','Type','Credit hours','Prerequisites'):[25,104,30,20,78],
        ('Course code','Course title','Program outcome codes'):[25,150,82],
        ('Code','Indicator','Target','Actual','Method and source'):[25,65,25,25,117],
        ('Requirement category','Courses','Credit hours','Percentage of program hours'):[137,25,35,60]}.get(tuple(headers))
    if widths:
        result.autofit=False
        for column,width in zip(result.columns,widths):column.width=Mm(width)
        for row in result.rows:
            for cell,width in zip(row.cells,widths):cell.width=Mm(width)
    for index,row in enumerate(result.rows):
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next=index==0
                p.paragraph_format.space_after=Pt(4)
    spacer=document.add_paragraph()
    spacer.paragraph_format.space_before=Pt(0);spacer.paragraph_format.space_after=Pt(3);spacer.paragraph_format.line_spacing=Pt(1)
    return result

def specification(payload,record,approved):
    data=ProgramSpecification.model_validate(record['payload']).model_dump(mode='json')
    source=source_for(payload,data['layout_source'])
    if approved and any(not data[key] for key in ('aims','departments','coordinator','approval_date','approving_council','teaching_methods','assessment_methods','curriculum')):
        raise DocumentError('program_data_incomplete','Complete the source-aligned program specification fields before approved publication.')
    document=Document();section=document.sections[0]
    section.page_width,section.page_height=Mm(297),Mm(210)
    section.top_margin=section.bottom_margin=Mm(17);section.left_margin=section.right_margin=Mm(20)
    for name in ('Normal','Title','Heading 1','Heading 2'):
        document.styles[name].font.name='Times New Roman';document.styles[name].font.size=Pt(11 if name=='Normal' else 13)
        document.styles[name].font.color.rgb=RGBColor(0,0,0)
    document.add_paragraph('Program Specification','Title');document.add_paragraph(payload['study']['program']['name'])
    document.add_paragraph(f"{record['period']} · {'Approved study snapshot' if approved else 'Unapproved draft'}")
    document.add_paragraph('1 Basic Information','Heading 1')
    table(document,['Item','Value'],[(label,value) for label,value in [
        ('Award / degree',data['degree']),('Total program credit hours',data['credit_hours']),('Academic levels / years',data['duration_years']),('Participating departments',data['departments']),('Faculty',payload['study']['faculty']['name']),('Tracks / specializations',data['tracks']),('Partnerships',data['partnerships']),('Program coordinator',data['coordinator']),('Specification approval date',data['approval_date']),('Approving council and decision reference',data['approving_council'])]])
    document.add_paragraph('2 Program Aims','Heading 1');document.add_paragraph(data['aims'] or data['mission'])
    document.add_paragraph('3 Program Structure Curriculum','Heading 1')
    if data['components']:
        total=Decimal(data['credit_hours']);table(document,['Requirement category','Courses','Credit hours','Percentage of program hours'],[(r['category'],r['courses'],r['credit_hours'],str((Decimal(r['credit_hours'])/total*100).quantize(Decimal('.01')))) for r in data['components']])
    if data['curriculum']:table(document,['Course code','Course title','Type','Credit hours','Prerequisites'],[(r['code'],r['title'],r['course_type'],r['credit_hours'],r['prerequisites']) for r in data['curriculum']])
    else:document.add_paragraph('Curriculum records have not been entered for this program record.')
    document.add_paragraph('4 Academic Standards','Heading 1');document.add_paragraph(data['academic_reference'])
    table(document,['Program outcome','Description'],[(r['code'],r['text']) for r in data['plos']])
    document.add_paragraph('5 Matrix of Program Outcomes with Courses','Heading 1')
    if data['curriculum']:table(document,['Course code','Course title','Program outcome codes'],[(r['code'],r['title'],', '.join(r['outcomes'])) for r in data['curriculum']])
    else:document.add_paragraph('No curriculum mapping was supplied in this record.')
    document.add_paragraph('6 Teaching and Learning Strategies','Heading 1');document.add_paragraph(data['teaching_methods'] or 'Not recorded')
    document.add_paragraph('7 Student Assessment Strategies','Heading 1');document.add_paragraph(data['assessment_methods'] or 'Not recorded')
    document.add_paragraph('8 Program Key Performance Indicators','Heading 1')
    kpis=[r for r in payload.get('kpis',[]) if r.get('period')==record['period'] and r.get('approved_revision')==r.get('revision') and r.get('approved_by_id')]
    table(document,['Code','Indicator','Target','Actual','Method and source'],[(r['code'],r['title'],r.get('target'),r.get('actual'),r.get('source','')) for r in kpis])
    from backend.documents.selfstudy import _page_footer
    _page_footer(document)
    output=BytesIO();document.save(output)
    return output.getvalue(),{**source,'status':'source_aligned_editable_layout_requires_academic_acceptance','max_pages':None,'standard_narrative_max_pages':{}}

def generate_program_document(payload,kind,approved=False,dataset_id=None):
    record=select_dataset(payload,kind,dataset_id)
    if approved and (record.get('approved_revision')!=record['revision'] or not record.get('approved_by_id')):raise DocumentError('program_data_unreviewed','Review the selected program record before approved publication.')
    if kind=='qualification-description':
        from backend.documents.qualification import render_qualification
        data=QualificationDescription.model_validate(record['payload']).model_dump(mode='json')
        aligned={row['outcome_code'] for row in data['nqf_alignment'] if any(row[key] for key in ('knowledge','intellectual','professional','responsibility','communication','information_technology'))}
        if approved and (not data['council_date'] or not data['council_reference'] or (data['nqf_required'] and aligned!={row['code'] for row in data['plos']})):
            raise DocumentError('qualification_data_incomplete','Complete the council references and any required NQF mappings before approved publication.')
        return render_qualification(data,source_record=source_for(payload,data['layout_source']),approved=approved)
    if kind=='program-specification':return specification(payload,record,approved)
    from backend.documents.annual import annual_report
    return annual_report(payload,record,approved=approved)
