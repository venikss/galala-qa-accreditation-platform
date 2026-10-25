"""Editable contents with internal bookmarks and cached Word PAGEREF fields."""
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile,BadZipFile
from lxml import etree
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm,Pt
from backend.documents.errors import DocumentError
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';NS={'w':W};TAG='galala-contents-v1'

def add_contents(document,*,rtl=True):
    title='فهرس المحتوى' if rtl else 'Contents'
    paragraph=document.add_paragraph(title,'Heading 1')
    if rtl:
        paragraph._p.get_or_add_pPr().append(OxmlElement('w:bidi'))
    block=OxmlElement('w:sdt');props=OxmlElement('w:sdtPr');tag=OxmlElement('w:tag');tag.set(qn('w:val'),TAG);props.append(tag)
    alias=OxmlElement('w:alias');alias.set(qn('w:val'),title);props.append(alias);block.append(props);block.append(OxmlElement('w:sdtContent'));paragraph._p.addnext(block)
    return block

def populate_contents(document,*,rtl=True):
    root=document.element;blocks=root.xpath('.//w:sdt[w:sdtPr/w:tag[@w:val="'+TAG+'"]]')
    if not blocks:return
    block=blocks[0];title=block.find('w:sdtPr/w:alias',NS).get(qn('w:val'))
    headings=[p for p in document.paragraphs if p.style.style_id=='Heading1' and p.text.strip() and p.text.strip()!=title]
    if not headings:return
    table=document.add_table(rows=1,cols=2);table.autofit=False
    width=(document.sections[0].page_width-document.sections[0].left_margin-document.sections[0].right_margin)/36000
    for col,size in zip(table.columns,(width-22,22)):col.width=Mm(size)
    if rtl:table._tbl.tblPr.append(OxmlElement('w:bidiVisual'))
    borders=OxmlElement('w:tblBorders')
    for name in ('top','left','bottom','right','insideH','insideV'):
        border=OxmlElement('w:'+name);border.set(qn('w:val'),'nil');borders.append(border)
    table._tbl.tblPr.append(borders)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    table.cell(0,0).text='القسم' if rtl else 'Section';table.cell(0,1).text='الصفحة' if rtl else 'Page'
    for index,heading in enumerate(headings,1):
        name=f'galala_contents_{index:04d}';start=OxmlElement('w:bookmarkStart');start.set(qn('w:id'),str(30000+index));start.set(qn('w:name'),name)
        end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(30000+index));heading._p.insert(1 if heading._p.pPr is not None else 0,start);heading._p.append(end)
        row=table.add_row();p=row.cells[0].paragraphs[0];link=OxmlElement('w:hyperlink');link.set(qn('w:anchor'),name)
        run=OxmlElement('w:r');text=OxmlElement('w:t');text.text=heading.text;run.append(text);link.append(run);p._p.append(link)
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),f'PAGEREF {name} \\h');r=OxmlElement('w:r');t=OxmlElement('w:t');t.text='1';r.append(t);field.append(r);row.cells[1].paragraphs[0]._p.append(field)
    for i,row in enumerate(table.rows):
        for cell,size in zip(row.cells,(width-22,22)):
            cell.width=Mm(size)
            for paragraph in cell.paragraphs:
                pr=paragraph._p.get_or_add_pPr();jc=OxmlElement('w:jc');jc.set(qn('w:val'),'start' if rtl else 'left');pr.append(jc)
                if rtl:pr.append(OxmlElement('w:bidi'))
                paragraph.paragraph_format.space_after=Pt(5);paragraph.paragraph_format.line_spacing=1.15
                for run in paragraph._p.iter(qn('w:r')):
                    rpr=run.find(qn('w:rPr'))
                    if rpr is None:rpr=OxmlElement('w:rPr');run.insert(0,rpr)
                    fonts=OxmlElement('w:rFonts')
                    for family in ('ascii','hAnsi','cs'):fonts.set(qn('w:'+family),'Times New Roman')
                    rpr.append(fonts)
                    for tag,val in [('sz','24'),('szCs','24'),('color','000000')]:
                        prop=OxmlElement('w:'+tag);prop.set(qn('w:val'),val);rpr.append(prop)
                    if i==0:rpr.append(OxmlElement('w:b'))
    block.find(qn('w:sdtContent')).append(table._tbl)
    update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');document.settings.element.append(update)

def contents_fields(raw):
    try:
        with ZipFile(BytesIO(raw)) as z:root=etree.fromstring(z.read('word/document.xml'),parser=etree.XMLParser(resolve_entities=False,no_network=True))
        result={}
        for field in root.xpath('.//w:sdt[w:sdtPr/w:tag[@w:val="'+TAG+'"]]//w:fldSimple',namespaces=NS):
            name=field.get('{'+W+'}instr','').split()
            if len(name)>1 and name[0]=='PAGEREF' and name[1].startswith('galala_contents_'):
                result[name[1]]=''.join(field.xpath('.//w:t/text()',namespaces=NS))
        return result
    except (BadZipFile,KeyError,etree.XMLSyntaxError):return {}

def cache_contents_pages(raw,pages):
    output=BytesIO()
    with ZipFile(BytesIO(raw)) as source,ZipFile(output,'w') as destination:
        root=etree.fromstring(source.read('word/document.xml'),parser=etree.XMLParser(resolve_entities=False,no_network=True))
        for field in root.xpath('.//w:fldSimple',namespaces=NS):
            parts=field.get('{'+W+'}instr','').split()
            if len(parts)>1 and parts[0]=='PAGEREF' and parts[1] in pages:
                texts=field.xpath('.//w:t',namespaces=NS)
                for i,text in enumerate(texts):text.text=str(pages[parts[1]]) if i==0 else ''
        for item in source.infolist():destination.writestr(item,etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True) if item.filename=='word/document.xml' else source.read(item.filename))
    return output.getvalue()

def rendered_contents_pages(pdf,names):
    from pypdf import PdfReader
    reader=PdfReader(BytesIO(pdf));pages={}
    for name in names:
        encoded=name.replace('_','5F');dest=reader.named_destinations.get(name) or reader.named_destinations.get('/'+encoded) or reader.named_destinations.get(encoded)
        if dest is None:raise DocumentError('pagination_unavailable','The converter did not preserve the contents bookmarks. Publication was stopped.')
        number=reader.get_destination_page_number(dest)
        if number is None or number<0:raise DocumentError('pagination_unavailable','A contents page reference could not be resolved.')
        pages[name]=str(number+1)
    return pages,len(reader.pages)
