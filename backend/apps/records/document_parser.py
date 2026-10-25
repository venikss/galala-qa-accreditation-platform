"""Offline bounded text extraction executed in a disposable subprocess.

This module never fetches URLs, executes macros or renders external resources.
Locations identify source paragraphs/tables/pages; extraction is only a proposal.
"""
import json,re,sys,zipfile
from pathlib import Path

MAX_EXPANDED=64*1024*1024
MAX_TEXT=800_000
MAX_LOCATIONS=5000

def parse(path,extension):
    locations=[]
    if extension=='.docx':
        from lxml import etree
        with zipfile.ZipFile(path) as archive:
            infos=archive.infolist()
            if len(infos)>5000 or sum(x.file_size for x in infos)>MAX_EXPANDED:raise ValueError('Document archive expansion exceeds the safe limit.')
            raw=archive.read('word/document.xml')
            if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('External XML declarations are not supported.')
            root=etree.fromstring(raw,etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        table_number=0
        for i,node in enumerate(root.xpath('//w:body/w:p | //w:body/w:tbl',namespaces=ns)):
            if node.tag.endswith('tbl'):
                table_number+=1;vertical={};header=''
                for j,row in enumerate(node.xpath('./w:tr',namespaces=ns)):
                    cells=[]
                    for cell in row.xpath('./w:tc',namespaces=ns):
                        value='\n'.join(''.join(paragraph.xpath('.//w:t/text()',namespaces=ns)) for paragraph in cell.xpath('./w:p',namespaces=ns)).strip()
                        spans=cell.xpath('./w:tcPr/w:gridSpan/@w:val',namespaces=ns);span=int(spans[0]) if spans else 1
                        if span<1 or span>100:raise ValueError('Unsupported table column expansion.')
                        merged=cell.xpath('./w:tcPr/w:vMerge',namespaces=ns)
                        if merged and merged[0].get('{'+ns['w']+'}val')!='restart':value=vertical.get(len(cells),value)
                        for _ in range(span):
                            if merged:vertical[len(cells)]=value
                            else:vertical.pop(len(cells),None)
                            cells.append(value)
                    if j<2:header+=' '+' '.join(cells).lower()
                    if any(cells):locations.append({'location':{'table':table_number,'row':j+1},'text':' | '.join(cells),'cells':cells,'table_header':header})
            else:
                text=' '.join(node.xpath('.//w:t/text()',namespaces=ns)).strip()
                if text:locations.append({'location':{'paragraph':i+1},'text':text})
            if len(locations)>MAX_LOCATIONS:raise ValueError('Document contains too many extraction blocks.')
    elif extension=='.pdf':
        from pypdf import PdfReader
        reader=PdfReader(path,strict=True)
        if reader.is_encrypted:raise ValueError('Password-protected PDFs require manual entry.')
        if len(reader.pages)>200:raise ValueError('PDF exceeds the 200-page extraction limit.')
        for i,page in enumerate(reader.pages):
            text=(page.extract_text() or '').strip()
            if text:locations.append({'location':{'page':i+1},'text':text})
    else:raise ValueError('Only text-based PDF and DOCX documents support local extraction.')
    if sum(len(x['text']) for x in locations)>MAX_TEXT:raise ValueError('Extracted text exceeds the safe limit.')
    outcomes=[];clos=[];references=[];courses=[];seen=set();clo_seen=set();reference_seen=set()
    pattern=re.compile(r'^\s*([a-dA-D][.\-]?\d{1,2}|PLO[\s.\-]?\d{1,3}|CLO[\s.\-]?\d{1,3})\s*[).:\-–|]?\s+(.{5,})$')
    for block in locations:
        cells=block.get('cells',[]);header=block.get('table_header','')
        course_table=('course learning outcomes' in header or 'clos' in header) and ('program' in header or 'plo' in header or 'nars' in header)
        if course_table and len(cells)>=4:
            code=cells[2].strip();wording=cells[3].strip()
            if re.fullmatch(r'(?:CLO[\s.\-]?)?\d{1,3}|[a-dA-D][.\-]?\d{1,2}|CLO[\s.\-]?\d{1,3}',code,re.I) and wording and not wording.startswith('{{'):
                if (code,wording) not in clo_seen:
                    clos.append({'code':code,'text':wording,'po_code':cells[0].strip(),'po_text':cells[1].strip(),'location':block['location'],'uncertain':True});clo_seen.add((code,wording))
                pair=(cells[0].strip(),cells[1].strip())
                if all(pair) and pair not in reference_seen:
                    references.append({'code':pair[0],'text':pair[1],'location':block['location'],'kind':'reference_standard' if 'nars' in header or 'ars' in header else 'program_outcome','uncertain':True});reference_seen.add(pair)
            # Do not concatenate PO and CLO columns into a fabricated outcome.
            continue
        for line in block['text'].splitlines():
            match=pattern.match(line.strip())
            if match:
                code=match.group(1).replace(' ','');text=match.group(2).strip(' |')
                if (code,text) not in seen:
                    entry={'code':code,'text':text,'location':block['location'],'uncertain':True}
                    if code.upper().startswith('CLO'):clos.append(entry)
                    else:outcomes.append(entry)
                    seen.add((code,text))
        cells=block.get('cells',[])
        if len(cells)>=2 and re.fullmatch(r'[A-Za-z]{2,8}[\s-]?\d{2,4}',cells[0].strip()):
            courses.append({'code':cells[0].replace(' ','').upper(),'title':cells[1],'location':block['location'],'uncertain':True})
    return {'locations':locations,'outcomes':outcomes,'clos':clos,'reference_outcomes':references,'courses':courses,'manual_verification_required':True}

if __name__=='__main__':
    try:
        if sys.platform!='win32':
            import resource
            resource.setrlimit(resource.RLIMIT_CPU,(20,20))
            # macOS rejects RLIMIT_AS; bounded input/expansion and wall timeout
            # still apply there. Linux workers additionally cap address space.
            if sys.platform.startswith('linux'):resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
            resource.setrlimit(resource.RLIMIT_FSIZE,(2*1024*1024,2*1024*1024))
        result=parse(sys.argv[1],sys.argv[2]);print(json.dumps({'ok':True,'data':result},ensure_ascii=False))
    except Exception as exc:print(json.dumps({'ok':False,'error':str(exc)[:300]}))
