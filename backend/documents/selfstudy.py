"""Editable report generation from frozen study records and supplied template rules.

The supplied originals are references only. Their sample claims are never copied.
This implements their section/table structure, not a claim of pixel-identical layout.
"""
from __future__ import annotations

import io
import re
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from backend.documents.registry import template_for

RENDERER_VERSION = "galala-documents-5"
COMPLIANCE = {"fulfilled": "مستوف", "partially_fulfilled": "مستوف جزئيا", "partial": "مستوف جزئيا", "unfulfilled": "غير مستوف", "not_fulfilled": "غير مستوف", "not-fulfilled": "غير مستوف"}


def _rtl(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    props = paragraph._p.get_or_add_pPr()
    # Logical start keeps RTL alignment consistent in Word and Writer.
    props.find(qn('w:jc')).set(qn('w:val'), 'start')
    if props.find(qn("w:bidi")) is None:
        props.append(OxmlElement("w:bidi"))
    for run in paragraph.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(0, 0, 0)
        rpr = run._r.get_or_add_rPr()
        if rpr.find(qn("w:rtl")) is None:
            rpr.append(OxmlElement("w:rtl"))
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is not None:
            fonts.set(qn("w:cs"), "Times New Roman")


def _p(document, text, style=None):
    paragraph = document.add_paragraph(str(text or ""), style=style)
    _rtl(paragraph)
    return paragraph


def _bookmark(paragraph, name, number):
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(number))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(number))
    # A zero-length bookmark at the end of a paragraph is discarded by Writer's
    # DOCX importer. Span the paragraph's actual runs so PDF destinations survive.
    paragraph._p.insert(1 if paragraph._p.pPr is not None else 0, start)
    paragraph._p.append(end)


def _table(document, headers, rows, widths=None, *, auto_direction=False):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    props = table._tbl.tblPr
    props.append(OxmlElement("w:bidiVisual"))
    if widths:
        table.autofit=False
        for column,width in zip(table.columns,widths):column.width=Mm(width)
    header = table.rows[0]
    trpr = header._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:tblHeader"))
    for cell, text in zip(header.cells, headers):
        cell.text = str(text)
        for p in cell.paragraphs:
            _rtl(p)
            for r in p.runs:
                r.bold = True
    for values in rows:
        row = table.add_row()
        for cell, text in zip(row.cells, values):
            cell.text = str(text if text is not None else "")
            for p in cell.paragraphs:
                _rtl(p)
    for number,row in enumerate(table.rows):
        for index,cell in enumerate(row.cells):
            if widths:cell.width=Mm(widths[index])
            for paragraph in cell.paragraphs:
                if auto_direction and re.search(r'[A-Za-z]',paragraph.text) and not re.search(r'[\u0600-\u06ff]',paragraph.text):
                    paragraph.alignment=WD_ALIGN_PARAGRAPH.LEFT
                    paragraph._p.get_or_add_pPr().find(qn('w:bidi')).set(qn('w:val'),'0')
                    for run in paragraph.runs:
                        run._r.get_or_add_rPr().find(qn('w:rtl')).set(qn('w:val'),'0')
                paragraph.paragraph_format.space_after=Pt(3)
                paragraph.paragraph_format.line_spacing=1.15
            if number==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EAF0F5');cell._tc.get_or_add_tcPr().append(shade)
    return table


def selected_payload(payload, scope="study", selection_id=""):
    """Remove unrelated records from a scoped export; never leak the full study."""
    import copy
    from backend.documents.errors import DocumentError
    output = copy.deepcopy(payload)
    standards = output.get("framework", {}).get("standards", [])
    allowed = {str(ind["id"]) for st in standards for ind in st.get("indicators", [])}
    applicability = {x["indicator_id"]: x.get("applicable", True) for x in output.get("applicability", [])}
    allowed = {key for key in allowed if applicability.get(key, True)}
    if scope == "indicator":
        allowed &= {selection_id}
    elif scope == "standard":
        allowed &= {str(ind["id"]) for st in standards if st["id"] == selection_id for ind in st.get("indicators", [])}
    elif scope != "study":
        raise DocumentError("invalid_scope", "Unknown export scope.")
    if not allowed:
        raise DocumentError("empty_selection", "The selected scope contains no applicable indicators.")
    for standard in standards:
        standard["indicators"] = [x for x in standard.get("indicators", []) if x["id"] in allowed]
    framework = output["framework"]
    framework["standards"] = [x for x in standards if x["indicators"]]
    framework["standardCount"] = len(framework["standards"])
    framework["indicatorCount"] = len(allowed)
    framework["requirementCount"] = sum(len(i.get("requirements", [])) for s in framework["standards"] for i in s["indicators"])
    output["responses"] = [x for x in output.get("responses", []) if x["indicator_id"] in allowed]
    if scope != "study":
        output["applicability"] = [x for x in output.get("applicability", []) if x["indicator_id"] in allowed]
    output["evidence_links"] = [x for x in output.get("evidence_links", []) if x["indicator_id"] in allowed]
    version_ids = {str(x["evidence_version"]) for x in output["evidence_links"]}
    if scope == 'study':
        version_ids.update(str(key) for dataset in output.get('datasets',[]) if dataset.get('approved_revision') == dataset.get('revision') and dataset.get('approved_by_id') for key in dataset.get('payload',{}).get('evidence_versions',[]))
    evidence = []
    for item in output.get("evidence", []):
        item["versions"] = [x for x in item.get("versions", []) if str(x["id"]) in version_ids]
        if item["versions"]:
            evidence.append(item)
    output["evidence"] = evidence
    # Broad study sections and academic datasets are not indicator-specific.
    if scope != "study":
        for key in ("sections", "courses", "kpis", "actions", "surveys", "reviews", "datasets"):
            output[key] = []
        output["study"]["profile"] = {}
        allowed_keys = {"study", "framework", "template", "template_registry", "applicability", "responses", "evidence", "evidence_links", "sections", "courses", "kpis", "actions", "surveys", "reviews", "data_provenance"}
        output = {key: value for key, value in output.items() if key in allowed_keys}
    return output


def generate_report(payload, *, kind="self-study", approved=False):
    study = payload["study"]
    framework = payload["framework"]
    full_scope=study.get('profile')=='full' and any(str(item.get('code'))=='11' for item in framework.get('standards',[]))
    record = template_for(kind, framework.get("type", "institutional"),full_scope=full_scope)
    excluded_codes = set(record.get("excluded_standard_codes", []))
    if any(str(item.get("code")) in excluded_codes for item in framework.get("standards", [])):
        from backend.documents.errors import DocumentError
        raise DocumentError("template_scope_mismatch", "The supplied faculty template excludes postgraduate standard 11. Select its matching applicability profile or register a full-scope template.")
    registry = payload.get("template_registry", [])
    pinned = next((x for x in registry if x.get("id") == record["id"]), None)
    if (registry and (not pinned or pinned.get("sha256") != record["sha256"])) or (approved and not pinned):
        from backend.documents.errors import DocumentError
        raise DocumentError("template_integrity_failed", "The source template differs from the version frozen with this study.")
    document = Document()
    _page_footer(document)
    section = document.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.top_margin = section.bottom_margin = Mm(20)
    section.left_margin = section.right_margin = Mm(20)
    for name in ("Normal", "Title", "Heading 1", "Heading 2", "Heading 3"):
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(12 if name == "Normal" else 14)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.line_spacing = 1.5
    document.core_properties.title = "تقرير الدراسة الذاتية" if kind != "review" else "تقرير مراجعة الدراسة الذاتية"
    document.core_properties.author = "Galala University"
    if payload.get('data_provenance',{}).get('simulated'):
        document.core_properties.comments='Demonstration data; academic verification is required. Generated for local preview.'
    _p(document, document.core_properties.title, "Title")
    _p(document, study.get("title", ""))
    _p(document, study.get("faculty", {}).get("name", ""))
    if study.get("program"):
        _p(document, study["program"].get("name", ""))
    _p(document, f"العام الأكاديمي {study.get('academic_year', '')}")
    _p(document, "نسخة معتمدة" if approved else "مسودة غير معتمدة")
    document.add_page_break()
    excluded = [x for x in payload.get("applicability", []) if not x.get("applicable", True)]
    if excluded:
        _p(document, "نطاق التطبيق والاستبعادات", "Heading 1")
        _table(document, ["المؤشر المستبعد", "مبرر الاستبعاد"], [(x["indicator_id"], x.get("reason", "")) for x in excluded])
    from backend.documents.contents import add_contents,populate_contents
    add_contents(document,rtl=True)
    document.add_page_break()
    sections = {x["key"]: x for x in payload.get("sections", [])}
    for key, title in [("executive_summary", "الملخص التنفيذي"), ("introduction", "المقدمة"), ("methodology", "منهجية إعداد الدراسة الذاتية"), ("teams", "فرق الإعداد والمراجعة")]:
        _p(document, title, "Heading 1")
        _p(document, sections.get(key, {}).get("content") or "لم تسجل بيانات لهذا القسم")
    _p(document, "القسم الأول البيانات الوصفية عن المؤسسة والبرنامج", "Heading 1")
    profile = sections.get("profile", {}).get("content", "")
    if profile:
        _table(document, ["البند", "البيانات"], [("البيانات الوصفية", profile)])
    else:
        _p(document, "لم تستكمل البيانات الوصفية")
    for item in sorted(payload.get("sections", []), key=lambda x: x.get("order", 0)):
        if item["key"] not in {"profile", "executive_summary", "introduction", "methodology", "teams", "conclusion"}:
            _p(document, item.get("title", item["key"]), "Heading 2")
            _p(document, item.get("content", ""))
    datasets = [x for x in payload.get('datasets',[]) if x.get('approved_revision') == x.get('revision') and x.get('approved_by_id')]
    if datasets:
        _p(document, 'البيانات الأكاديمية والإحصائية المراجعة', 'Heading 1')
        if framework.get('type')=='institutional':
            _faculty_datasets(document,datasets,payload)
        else:
            for dataset in datasets:
                _p(document, f"{dataset.get('title','')} · {dataset.get('period','')}", 'Heading 2')
                _dataset_table(document, dataset)
        academic = payload.get('academic_summary',{})
        if academic.get('results'):
            _p(document, 'تحقق نواتج التعلم - ملاحظات التقييم الموزونة', 'Heading 2')
            _table(document, ['الناتج','الفترة','الفوج','إصدار المنهج','النسبة','المستهدف'], [(r['plo_code'],r['period'],r['cohort'],r['method_version'],r['percentage'],r['target_percent']) for r in academic['results']])
            _p(document, academic.get('interpretation',''))
    _p(document, "القسم الثاني التقويم الذاتي وفق معايير الاعتماد", "Heading 1")
    responses = {x["indicator_id"]: x for x in payload.get("responses", [])}
    evidence_by_version = {str(v["id"]): (e, v) for e in payload.get("evidence", []) for v in e.get("versions", [])}
    links = payload.get("evidence_links", [])
    reviews = payload.get("reviews", [])
    summary = []
    for standard in framework.get("standards", []):
        _p(document, f"المعيار {standard.get('code', '')} {standard.get('titleAr', standard.get('titleEn', ''))}", "Heading 1")
        rows = []
        for indicator in standard.get("indicators", []):
            answer = responses.get(indicator["id"], {})
            compliance = COMPLIANCE.get(answer.get("compliance"), "لم يقيم")
            label = f"{indicator.get('code', '')} {indicator.get('titleAr', indicator.get('titleEn', ''))}"
            summary.append((indicator.get("code", ""), compliance))
            if kind == "review" and framework.get("type") == "program":
                citations = [evidence_by_version.get(str(link["evidence_version"]), ({}, {}))[0].get("code", "") for link in links if link["indicator_id"] == indicator["id"]]
                comments = "\n".join(str(x.get("comment", x.get("comments", ""))) for x in reviews if x.get("indicator_id") == indicator["id"])
                rows.append((label, comments, "\n".join(citations), answer.get("weaknesses", "")))
            else:
                rows.append((label, "✓" if compliance == "مستوف" else "", "✓" if compliance == "مستوف جزئيا" else "", "✓" if compliance == "غير مستوف" else ""))
        headers = ["مؤشر التقييم", "التعليق على الممارسات", "الوثائق والأدلة", "مقترحات التحسين"] if kind == "review" and framework.get("type") == "program" else ["مؤشر التقييم", "مستوف", "مستوف جزئيا", "غير مستوف"]
        _table(document, headers, rows)
        narrative = _p(document, "الوصف التحليلي", "Heading 2")
        bookmark_code = str(standard.get("code", ""))
        bookmark_index = int(standard.get("order", standard.get("code", 0))) * 2 + 100
        _bookmark(narrative, f"galala_narrative_{bookmark_code}_start", bookmark_index)
        for indicator in standard.get("indicators", []):
            answer = responses.get(indicator["id"], {})
            _p(document, f"المؤشر {indicator.get('code', '')}", "Heading 2")
            _p(document, answer.get("narrative") or "لم يسجل وصف للممارسات")
            if kind != "review":
                for key, title in [("strengths", "نقاط القوة"), ("weaknesses", "نقاط الضعف")]:
                    _p(document, title, "Heading 3")
                    _p(document, answer.get(key) or "لم تسجل بيانات")
            _p(document, "الأدلة والوثائق", "Heading 3")
            for link in links:
                if link["indicator_id"] == indicator["id"]:
                    evidence, version = evidence_by_version[str(link["evidence_version"])]
                    _p(document, f"{evidence.get('code', '')} {evidence.get('title', '')} إصدار {version.get('number', '')} {version.get('original_name', '')}")
        _bookmark(document.paragraphs[-1], f"galala_narrative_{bookmark_code}_end", bookmark_index + 1)
    _p(document, "المصفوفة التلخيصية النهائية", "Heading 1")
    _table(document, ["المؤشر", "التقييم"], summary)
    _p(document, "الخاتمة وخطط التحسين", "Heading 1")
    _p(document, sections.get("conclusion", {}).get("content") or "لم تسجل خاتمة")
    action_status = {'open':'مفتوح', 'in_progress':'قيد التنفيذ', 'completed':'مكتمل', 'impact_verified':'تم التحقق من الأثر'}
    _table(document, ["الإجراء التحسيني", "المسؤول", "الموعد", "الحالة"], [(a.get("title", a.get("description", "")), a.get("owner_name", a.get("owner", "")), a.get("deadline", ""), action_status.get(a.get("status"), a.get("status", ""))) for a in payload.get("actions", [])])
    if payload.get("kpis"):
        _p(document, "مؤشرات الأداء", "Heading 1")
        _table(document, ["المؤشر", "خط الأساس", "المستهدف", "الفعلي", "المصدر"], [(k.get("name", k.get("title", "")), k.get("baseline", ""), k.get("target", ""), k.get("actual", ""), k.get("source", "")) for k in payload["kpis"]])
    _p(document, "جدول الملاحق", "Heading 1")
    _table(document, ["رمز الوثيقة", "العنوان", "الإصدار", "اسم الملف"], [(e.get("code", ""), e.get("title", ""), v.get("number", ""), v.get("original_name", "")) for e in payload.get("evidence", []) for v in e.get("versions", [])])
    if approved and payload.get("approval"):
        _p(document, "سجل الاعتماد", "Heading 1")
        approval = payload["approval"]
        _table(document, ["البند", "القيمة"], [("رقم النسخة المعتمدة", approval.get("snapshot_id", "")), ("معرف المعتمد", approval.get("recorded_by", "")), ("تاريخ الاعتماد", approval.get("recorded_at", ""))])
    populate_contents(document,rtl=True)
    data = io.BytesIO()
    document.save(data)
    return data.getvalue(), record


def generate_register(payload):
    document = Document()
    _page_footer(document)
    section = document.sections[0]
    section.page_width, section.page_height = Mm(297), Mm(210)
    section.left_margin = section.right_margin = Mm(15)
    _p(document, "سجل الأدلة والوثائق", "Title")
    _p(document, payload["study"].get("title", ""))
    versions = {str(v["id"]): (e, v) for e in payload.get("evidence", []) for v in e.get("versions", [])}
    rows = []
    for link in payload.get("evidence_links", []):
        evidence, version = versions[str(link["evidence_version"])]
        rows.append((link["indicator_id"], link["requirement_id"], evidence.get("code", ""), evidence.get("title", ""), version.get("number", ""), version.get("original_name", ""), version.get("sha256", "")))
    _table(document, ["المؤشر", "المتطلب", "رمز الدليل", "العنوان", "الإصدار", "الملف", "بصمة الملف"], rows)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


DATA_LABELS = {'source':'المصدر','mission':'الرسالة','vision':'الرؤية','establishment':'النشأة','academic_units':'الوحدات الأكاديمية','governance':'الحوكمة','name':'الاسم','role':'الدور','affiliation':'الجهة','responsibilities':'المسؤوليات','cohort':'الفوج','admitted':'المقبولون','enrolled':'المقيدون','progressed':'المنتقلون','completed':'الخريجون','withdrew':'المنسحبون','surveyed_graduates':'الخريجون المستطلعون','employed':'العاملون','boundary_definition':'تعريف المجموعة والفترة','staff_code':'رمز عضو الهيئة','qualification':'المؤهل','appointment':'التعيين','teaching_load_hours':'ساعات العبء التدريسي','development_hours':'ساعات التنمية','category':'الفئة','facility':'المرفق','capacity':'السعة','budget':'الموازنة','currency':'العملة','safety_review':'مراجعة السلامة','degree':'الدرجة','duration_years':'مدة الدراسة','credit_hours':'الساعات المعتمدة','academic_reference':'المرجعية الأكاديمية','analysis':'التحليل','strengths':'نقاط القوة','weaknesses':'نقاط الضعف','follow_up':'المتابعة','course_id':'معرف المقرر','course_revision':'إصدار المقرر','clo_code':'ناتج المقرر','plo_code':'ناتج البرنامج','weight':'الوزن','assessment_code':'رمز التقييم','method_version':'إصدار المنهج','criterion':'معيار التحقق','threshold_percent':'حد التحقق','target_percent':'المستهدف','assessed':'عدد ملاحظات التقييم','achieved':'عدد الملاحظات المحققة'}

DATA_LABELS.update({'qualification_name_ar': 'اسم المؤهل بالعربية', 'qualification_name_en': 'اسم المؤهل بالإنجليزية', 'awarding_body': 'الجهة المانحة', 'council_date': 'تاريخ المجلس المختص', 'council_reference': 'مرجع قرار المجلس', 'aims': 'أهداف البرنامج', 'departments': 'الأقسام المشاركة', 'coordinator': 'منسق البرنامج', 'tracks': 'المسارات والتخصصات', 'partnerships': 'الشراكات', 'approval_date': 'تاريخ الاعتماد', 'approving_council': 'المجلس المعتمد ومرجع القرار', 'teaching_methods': 'استراتيجيات التعليم والتعلم', 'assessment_methods': 'استراتيجيات تقويم الطلاب', 'report_language':'لغة التقرير','delivery_review':'مراجعة تنفيذ المقررات','assessment_review':'مراجعة التقييم','curriculum_review':'مراجعة الخطة الدراسية','stakeholder_review':'مراجعة آراء أصحاب المصلحة','previous_actions_review':'مراجعة إجراءات التحسين السابقة','recommendations':'التوصيات','nqf_required':'مطلوبية مصفوفة الإطار الوطني للمؤهلات', 'nqf_exemption_reason':'سبب عدم انطباق مصفوفة المؤهلات'})

DATA_LABELS.update({'edition':'الإصدار','effective_from':'بداية السريان','effective_until':'نهاية السريان',
    'profile':'نمط السياسة','reference':'المرجع','week_count':'عدد الأسابيع','credit_maximum':'الحد الأعلى للساعات',
    'max_weekly_hours':'الحد الأعلى للساعات الأسبوعية','fractional_credits':'السماح بكسور الساعات',
    'cognitive_levels':'المستويات المعرفية','required_evidence':'الأدلة المطلوبة',
    'required_examination_categories':'فئات الاختبارات المطلوبة','assessment_groups':'أوزان مجموعات التقييم',
    'category':'الفئة','percentage':'النسبة المئوية','courses':'المقررات','code':'الرمز','title':'العنوان',
    'department':'القسم','level':'المستوى','semester':'الفصل الدراسي',
    'credit_theoretical':'ساعات نظرية','credit_practical':'ساعات عملية','credit_other':'ساعات أخرى',
    'prerequisites':'المتطلبات السابقة'})

DATA_VALUES={'flexible':'مرن','legacy':'تقليدي','Remember':'التذكر','Understand':'الفهم','Apply':'التطبيق',
    'Analyze':'التحليل','Evaluate':'التقويم','Create':'الإبداع','Compulsory':'إجباري','Elective':'اختياري',
    'Fall':'الخريف','Spring':'الربيع','Summer':'الصيف','project':'مشروع','midterm':'اختبار منتصف الفصل',
    'final_written':'اختبار تحريري نهائي','final_practical':'اختبار عملي نهائي','final_oral':'اختبار شفهي نهائي',
    'practical':'اختبار عملي','oral':'اختبار شفهي','coursework_results':'نتائج أعمال الفصل'}


def _dataset_value(value):
    """Format nested metadata as readable text, never Python object reprs."""
    if isinstance(value,bool):return 'نعم' if value else 'لا'
    if isinstance(value,dict):
        return '\n'.join(f'{DATA_LABELS.get(key,key)}: {_dataset_value(item)}' for key,item in value.items() if not key.startswith('_'))
    if isinstance(value,list):return '\n'.join(_dataset_value(item) for item in value)
    if value is None:return ''
    return DATA_VALUES.get(str(value),str(value))


def _catalog_table(document,courses):
    """A source catalog is one course per row, with optional credit details."""
    _p(document,'فهرس المقررات','Heading 3')
    _p(document,'الشرطة تعني أن البيان غير محدد في المصدر. لا تستنتج الساعات أو المتطلبات السابقة من الحقول الفارغة.')
    departments={}
    for course in courses:departments.setdefault(course.get('department',''),[]).append(course)
    for department,items in departments.items():
        if department:_p(document,department,'Heading 3')
        fields=('code','title','course_type','level','semester')
        _table(document,['رمز المقرر','اسم المقرر','النوع','المستوى','الفصل الدراسي'],
            [[_dataset_value(row.get(key)) if row.get(key) not in (None,'') else '—' for key in fields] for row in items],
            [22,72,26,22,28],auto_direction=True)
        details=[key for key in ('credit_theoretical','credit_practical','credit_other','prerequisites')
                 if any(row.get(key) not in (None,'') for row in items)]
        if not any(key.startswith('credit_') for key in details):
            _p(document,'بيانات الساعات غير محددة في مصدر الفهرس.')
        if details:
            _p(document,'الساعات والمتطلبات السابقة المسجلة','Heading 3')
            _p(document,'يعرض الجدول البيانات الواردة في المصدر فقط. لا يعني غياب المقرر عدم وجود متطلبات سابقة.')
            detail_rows=[row for row in items if any(row.get(key) not in (None,'') for key in details)]
            widths=[22]+[148/len(details)]*len(details)
            if 'prerequisites' in details and len(details)>1:
                widths=[22]+[72/(len(details)-1)]*(len(details)-1)+[76]
            _table(document,['رمز المقرر',*(DATA_LABELS[key] for key in details)],
                [[_dataset_value(row.get(key)) if row.get(key) not in (None,'') else '—' for key in ('code',*details)] for row in detail_rows],
                widths,auto_direction=True)

def _dataset_table(document, dataset):
    rows = []
    for key, value in dataset.get('payload',{}).items():
        if key.startswith('_') or key in ('evidence_versions','plos','curriculum','components','nqf_alignment','layout_source','courses','assessment_groups'): continue
        if key=='report_language':value='العربية' if value=='ar' else 'الإنجليزية'
        if value not in (None,'',[],{}):rows.append((DATA_LABELS.get(key,key),_dataset_value(value)))
    if rows:_table(document,['البند','البيانات'],rows,auto_direction=True)
    if dataset.get('payload',{}).get('plos'):
        _table(document,['رمز الناتج','وصف الناتج'],[(r['code'],r['text']) for r in dataset['payload']['plos']],auto_direction=True)
    data=dataset.get('payload',{})
    if data.get('courses'):_catalog_table(document,data['courses'])
    if data.get('assessment_groups'):
        _p(document,DATA_LABELS['assessment_groups'],'Heading 3')
        _table(document,['الفئة','النسبة المئوية'],[(_dataset_value(row.get('category','')),row.get('percentage','')) for row in data['assessment_groups']],auto_direction=True)
    if data.get('components'):
        _table(document,['فئة المتطلبات','عدد المقررات','الساعات المعتمدة'],[(r['category'],r['courses'],r['credit_hours']) for r in data['components']],auto_direction=True)
    if data.get('curriculum'):
        _table(document,['رمز المقرر','اسم المقرر','النوع','الساعات','المتطلبات السابقة','المخرجات'],[(r['code'],r['title'],r['course_type'],r['credit_hours'],r.get('prerequisites',''),', '.join(r.get('outcomes',[]))) for r in data['curriculum']],auto_direction=True)
    if data.get('nqf_alignment'):
        fields=('knowledge','intellectual','professional','responsibility','communication','information_technology')
        _table(document,['المخرج','المعرفة','المهارات الذهنية','المهارات المهنية','المسؤولية','التواصل','تكنولوجيا المعلومات'],[(r['outcome_code'],*('X' if r.get(key) else '' for key in fields)) for r in data['nqf_alignment']])
    if dataset.get('payload',{}).get('evidence_versions'):
        _p(document,'المصادر: '+', '.join(dataset['payload']['evidence_versions']))


def _faculty_datasets(document,datasets,payload):
    """Comparable faculty records belong in compact tables, not 84 field tables."""
    grouped={}
    for item in datasets:grouped.setdefault(item['kind'],[]).append(item)
    layouts={
        'students':('الطلاب والخريجون',['الفوج','المقبولون','المقيدون','المنتقلون','الخريجون','المنسحبون'],['cohort','admitted','enrolled','progressed','completed','withdrew'],[45,25,25,25,25,25]),
        'staff':('أعضاء هيئة التدريس',['الرمز','الاسم','المؤهل','التعيين','العبء التدريسي','التنمية'],['staff_code','@title','qualification','appointment','teaching_load_hours','development_hours'],[18,38,30,32,25,27]),
        'resources':('الموارد والتسهيلات',['المرفق','الفئة','السعة','الموازنة','العملة','السلامة'],['facility','category','capacity','budget','currency','safety_review'],[43,28,15,27,15,42]),
        'team':('فرق الجودة والمراجعة',['الاسم','الدور','الجهة','المسؤوليات'],['name','role','affiliation','responsibilities'],[30,35,35,70]),
    }
    for kind,items in grouped.items():
        if kind in layouts:
            title,headers,fields,widths=layouts[kind]
            _p(document,title,'Heading 2')
            _table(document,headers,[[item.get('title','') if field=='@title' else item['payload'].get(field,'') for field in fields] for item in items],widths)
        elif kind=='course_catalog':
            _p(document,'فهارس المقررات والبرامج','Heading 2')
            _table(document,['الفهرس','الإصدار','عدد المقررات'],[(item['title'],item['payload'].get('edition',''),len(item['payload'].get('courses',[]))) for item in items],[90,50,30])
        else:
            for item in items:
                _p(document,item['title'],'Heading 2')
                _dataset_table(document,item)

def generate_program_document(payload, kind, approved=False):
    from backend.documents.errors import DocumentError
    target = 'program_specification' if kind == 'program-specification' else 'program_report'
    records = [x for x in payload.get('datasets',[]) if x.get('kind') == target]
    if not records or not payload['study'].get('program'):
        raise DocumentError('program_data_missing','Create the matching program academic records before generating this document.')
    document = Document()
    _page_footer(document)
    section = document.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    for name in ('Normal','Title','Heading 1'):
        document.styles[name].font.name = 'Times New Roman'
        document.styles[name].font.size = Pt(12)
    title = 'توصيف البرنامج' if target == 'program_specification' else 'التقرير السنوي للبرنامج'
    _p(document,title,'Title')
    _p(document,payload['study']['program']['name'])
    _p(document,'نسخة معتمدة' if approved else 'مسودة غير معتمدة')
    _p(document,'نموذج عمل منظم - يلزم التحقق من مطابقته للنموذج المعتمد بالجامعة')
    for record in records:
        _p(document,f"{record['title']} · {record['period']}",'Heading 1')
        _p(document,'بيانات مراجعة' if record.get('approved_revision') == record.get('revision') and record.get('approved_by_id') else 'بيانات لم تعتمد بعد')
        _dataset_table(document,record)
    courses = payload.get('courses',[])
    _p(document,'المقررات المسجلة ضمن نطاق البرنامج','Heading 1')
    _table(document,['رمز المقرر','الاسم','الفترة الأكاديمية','الإصدار'],[(c['course_code'],c['title'],' · '.join(str(c.get('payload',{}).get('course_info',{}).get(key,'')) for key in ('academic_year','semester')),c['revision']) for c in courses])
    summary = payload.get('academic_summary',{})
    if target == 'program_report' and summary.get('results'):
        _p(document,'ملاحظات التقييم الموزونة','Heading 1')
        _table(document,['الناتج','الفترة','الفوج','المنهج','النسبة'],[(r['plo_code'],r['period'],r['cohort'],r['method_version'],r['percentage']) for r in summary['results']])
        _p(document,summary.get('interpretation',''))
    result = io.BytesIO(); document.save(result)
    return result.getvalue(), {'id':'program-working-layout/v1','max_pages':None,'standard_narrative_max_pages':{},'status':'structured_working_layout_requires_university_template_acceptance'}


def _page_footer(document):
    paragraph = document.sections[0].footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    run = OxmlElement('w:r'); text = OxmlElement('w:t'); text.text='1'
    run.append(text); field.append(run); paragraph._p.append(field)
