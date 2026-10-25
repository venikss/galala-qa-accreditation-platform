"""Fill the retained qualification DOCX without copying example academic claims."""
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
from lxml import etree
from backend.documents.errors import DocumentError
from backend.documents.registry import ROOT

NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W='{'+NS['w']+'}'
def text(node):return ''.join(node.xpath('.//w:t/text()',namespaces=NS))

def paragraph_value(node,value):
    props=deepcopy(node.find(W+'pPr'))
    runs=node.xpath('.//w:rPr',namespaces=NS)
    runprops=deepcopy(runs[0]) if runs else None
    for child in list(node):node.remove(child)
    if props is not None:node.append(props)
    run=etree.SubElement(node,W+'r')
    if runprops is not None:run.append(runprops)
    content=etree.SubElement(run,W+'t');content.text=str(value or '');content.set('{http://www.w3.org/XML/1998/namespace}space','preserve')

def cell_value(cell,value):
    paragraphs=cell.findall(W+'p')
    if not paragraphs:paragraphs=[etree.SubElement(cell,W+'p')]
    paragraph_value(paragraphs[0],value)
    for p in paragraphs[1:]:cell.remove(p)

def cover_value(node,value):
    groups=node.findall('.//'+W+'txbxContent') or [node]
    for group in groups:
        texts=group.findall('.//'+W+'t')
        for i,t in enumerate(texts):t.text=value if i==0 else ''
        # Subtitle boxes in the supplied files are only 51–58 pt high.
        size=24 if len(value)<=60 else 20 if len(value)<=120 else 16 if len(value)<=220 else 12
        for tag in ('sz','szCs'):
            for item in group.findall('.//'+W+tag):item.set(W+'val',str(size))

def patch_table(table,rows,header_rows=1):
    original=table.findall(W+'tr')
    prototype=deepcopy(original[-1])
    for row in original[:header_rows]:
        props=row.find(W+'trPr')
        if props is None:props=etree.SubElement(row,W+'trPr')
        if props.find(W+'tblHeader') is None:etree.SubElement(props,W+'tblHeader')
    for row in original[header_rows:]:table.remove(row)
    for values in rows:
        row=deepcopy(prototype)
        for cell,value in zip(row.findall(W+'tc'),values):cell_value(cell,value)
        table.append(row)


def normalize_matrix(table):
    """Keep the source grid and grouped headers readable across page boundaries."""
    for index,row in enumerate(table.findall(W+'tr')):
        props=row.find(W+'trPr')
        if props is None:props=etree.SubElement(row,W+'trPr')
        etree.SubElement(props,W+'cantSplit')
        if index<2:etree.SubElement(props,W+'tblHeader')
        for cell in row.findall(W+'tc'):
            for p in cell.findall(W+'p'):
                ppr=p.find(W+'pPr')
                if ppr is None:ppr=etree.SubElement(p,W+'pPr')
                for item in list(ppr):ppr.remove(item)
                etree.SubElement(ppr,W+'bidi').set(W+'val','0')
                etree.SubElement(ppr,W+'jc').set(W+'val','left' if index<2 or cell is row.findall(W+'tc')[-1] else 'center')
                etree.SubElement(ppr,W+'spacing').set(W+'after','60')
                if index<2:etree.SubElement(ppr,W+'keepNext')
                for run in p.findall(W+'r'):
                    rpr=run.find(W+'rPr')
                    if rpr is None:rpr=etree.SubElement(run,W+'rPr')
                    for item in list(rpr):rpr.remove(item)
                    fonts=etree.SubElement(rpr,W+'rFonts')
                    for family in ('ascii','hAnsi','cs'):fonts.set(W+family,'Times New Roman')
                    for tag,val in [('sz','16'),('szCs','16'),('color','000000')]:etree.SubElement(rpr,W+tag).set(W+'val',val)
                    if index<2:etree.SubElement(rpr,W+'b')


def render_qualification(data,*,source_record,approved=False):
    path=ROOT/source_record['filename']
    raw=path.read_bytes()
    from hashlib import sha256
    if sha256(raw).hexdigest()!=source_record['sha256']:raise DocumentError('template_integrity_failed','The qualification template differs from the frozen source.')
    with ZipFile(BytesIO(raw)) as source:
        root=etree.fromstring(source.read('word/document.xml'),parser=etree.XMLParser(resolve_entities=False,no_network=True))
        body=root.find(W+'body');tables=body.findall(W+'tbl')
        if len(tables)!=4:raise DocumentError('template_structure_changed','The qualification template structure must be reviewed before use.')
        headings={}
        for node in body.findall(W+'p'):
            value=text(node).strip()
            for key in ('2- Qualification','3- Qualification','4- Adopted','5- Matrix'):
                if value.startswith(key):headings[key]=node
        if len(headings)!=4:raise DocumentError('template_structure_changed','The qualification template headings must be reviewed before use.')
        # Retain cover shapes and source typography, replace each fallback copy's name.
        for node in list(body)[:list(body).index(tables[0])]:
            value=text(node).strip()
            if value and 'Qualification Description' not in value and 'Basic Information' not in value:
                cover_value(node,data['qualification_name_en'])
        for row,value in zip(tables[0].findall(W+'tr'),(data['qualification_name_ar'],data['qualification_name_en'],data['awarding_body'])):cell_value(row.findall(W+'tc')[-1],value)
        start,end=headings['2- Qualification'],headings['3- Qualification']
        prototype=etree.Element(W+'p')
        props=etree.SubElement(prototype,W+'pPr');etree.SubElement(props,W+'spacing').set(W+'after','120')
        run=etree.SubElement(prototype,W+'r');font=etree.SubElement(run,W+'rPr')
        etree.SubElement(font,W+'rFonts').set(W+'ascii','Times New Roman');etree.SubElement(font,W+'sz').set(W+'val','22')
        for node in list(body)[list(body).index(start)+1:list(body).index(end)]:body.remove(node)
        for outcome in data['plos']:
            p=deepcopy(prototype);paragraph_value(p,f"{outcome['code']}  {outcome['text']}");body.insert(list(body).index(end),p)
        patch_table(tables[1],[(c['code'],c['title'],c['course_type'],c['credit_hours'],c['prerequisites'],', '.join(c['outcomes'])) for c in data['curriculum']])
        start,end=headings['4- Adopted'],headings['5- Matrix']
        for node in list(body)[list(body).index(start)+1:list(body).index(end)]:body.remove(node)
        for label,value in [('Adopted Academic Standards',data['academic_reference']),('Governing Council Date',data['council_date']),('Governing Council Decision Reference',data['council_reference'])]:
            p=deepcopy(prototype);paragraph_value(p,f'{label}: {value}');body.insert(list(body).index(end),p)
        # Preserve grouped NQF headers; replace all example/blank response rows.
        fields=('information_technology','communication','responsibility','professional','intellectual','knowledge')
        patch_table(tables[2],[tuple('X' if row[field] else '' for field in fields)+(row['outcome_code'],) for row in data['nqf_alignment'] if data['nqf_required']],header_rows=2)
        if not data['nqf_required']:
            reason=deepcopy(prototype);paragraph_value(reason,'NQF matrix applicability: '+data['nqf_exemption_reason']);body.insert(list(body).index(tables[2]),reason)
        normalize_matrix(tables[2])
        matrix_heading=headings['5- Matrix'];properties=matrix_heading.find(W+'pPr')
        if properties is None:properties=etree.SubElement(matrix_heading,W+'pPr')
        etree.SubElement(properties,W+'pageBreakBefore')
        for node in list(body)[list(body).index(matrix_heading):list(body).index(tables[2])]:
            if node.tag==W+'p':
                props=node.find(W+'pPr')
                if props is None:props=etree.SubElement(node,W+'pPr')
                etree.SubElement(props,W+'keepNext')
        # Never reproduce source signatures or council approvals as current facts.
        for cell,value in zip(tables[3].xpath('./w:tr/w:tc',namespaces=NS),('Institution stamp','','Name and signature of authorized representative')):cell_value(cell,value)
        p=deepcopy(prototype);paragraph_value(p,'Approved study snapshot' if approved else 'Unapproved draft');body.insert(list(body).index(tables[0]),p)
        # Only document.xml is changed. Styles, drawings, headers and source assets stay intact.
        output=BytesIO()
        with ZipFile(output,'w') as destination:
            for item in source.infolist():destination.writestr(item,etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True) if item.filename=='word/document.xml' else source.read(item.filename))
    return output.getvalue(),{**source_record,'status':'supplied_template_filled_requires_academic_acceptance','max_pages':None,'standard_narrative_max_pages':{}}
