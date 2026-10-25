from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import io
import zipfile

from docx import Document
from docx.oxml import OxmlElement

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _first_child_with_tag(parent, tag_suffix: str):
    for child in parent:
        if child.tag == f"{W}{tag_suffix}":
            return child
    return None


def _first_descendant_with_tag(parent, tag_suffix: str):
    for element in parent.iter():
        if element.tag == f"{W}{tag_suffix}":
            return element
    return None


def _replace_sdt_with_tc(row, placeholder: str) -> None:
    tr = row._tr
    children = list(tr)
    sdt = _first_child_with_tag(tr, "sdt")
    if sdt is None:
        return
    sdt_content = _first_child_with_tag(sdt, "sdtContent")
    if sdt_content is None:
        return
    tc = _first_child_with_tag(sdt_content, "tc")
    if tc is None:
        return

    tc_copy = deepcopy(tc)
    paragraph = _first_descendant_with_tag(tc_copy, "p")
    if paragraph is not None:
        for child in list(paragraph):
            paragraph.remove(child)
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = placeholder
        run.append(text)
        paragraph.append(run)

    tr.remove(sdt)
    tr.insert(children.index(sdt), tc_copy)


def _atomic_save(document: Document, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_suffix(destination.suffix + ".tmp")
    if temp_path.exists():
        temp_path.unlink()
    # Stable ZIP metadata keeps template hashes meaningful across image rebuilds.
    # Original templates remain untouched; only the derived package is normalized.
    generated = io.BytesIO()
    document.save(generated)
    with zipfile.ZipFile(io.BytesIO(generated.getvalue())) as source:
        with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as target:
            for name in sorted(source.namelist()):
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o600 << 16
                target.writestr(info, source.read(name))
    temp_path.replace(destination)


def normalize_course_spec_template(source: Path, destination: Path) -> None:
    document = Document(source)
    rows = document.tables[0].rows

    _replace_sdt_with_tc(rows[5], "{{course_type}}")
    _replace_sdt_with_tc(rows[6], "{{academic_level}}")
    _replace_sdt_with_tc(rows[11], "{{approval_date}}")

    rows[7].cells[1].text = "{{academic_program}}"
    rows[8].cells[1].text = "{{faculty}}"
    rows[9].cells[1].text = "{{university}}"
    rows[10].cells[1].text = "{{coordinator_name}}"
    rows[12].cells[1].text = "{{approval_attachment}}"

    if document.paragraphs and document.paragraphs[0].text.strip() == "{{course_overview}}":
        document.paragraphs[0].text = ""
    for index, paragraph in enumerate(document.paragraphs):
        if "Course Overview" in paragraph.text:
            for candidate in document.paragraphs[index + 1 : index + 6]:
                if "." in candidate.text:
                    candidate.text = "{{course_overview}}"
                    break
            break

    _atomic_save(document, destination)


def normalize_course_report_template(source: Path, destination: Path) -> None:
    document = Document(source)
    assessment_rows = document.tables[4].rows
    rows = document.tables[5].rows

    grade_header = rows[7].cells
    grade_count = rows[8].cells
    grade_pct = rows[9].cells
    grade_tail = rows[10].cells

    grade_header[0].text = "Grade"
    grade_count[0].text = "Number of students"
    grade_pct[0].text = "Percentage"

    for index, label in enumerate(["A+", "A", "B+", "B", "C+", "C", "D+", "D"], start=1):
        grade_header[index].text = label

    count_keys = [
        "{{grade_aplus_count}}",
        "{{grade_a_count}}",
        "{{grade_bplus_count}}",
        "{{grade_b_count}}",
        "{{grade_cplus_count}}",
        "{{grade_c_count}}",
        "{{grade_dplus_count}}",
        "{{grade_d_count}}",
    ]
    pct_keys = [
        "{{grade_aplus_pct}}",
        "{{grade_a_pct}}",
        "{{grade_bplus_pct}}",
        "{{grade_b_pct}}",
        "{{grade_cplus_pct}}",
        "{{grade_c_pct}}",
        "{{grade_dplus_pct}}",
        "{{grade_d_pct}}",
    ]
    for index, placeholder in enumerate(count_keys, start=1):
        grade_count[index].text = placeholder
    for index, placeholder in enumerate(pct_keys, start=1):
        if index < len(grade_pct):
            grade_pct[index].text = placeholder
    for cells in (grade_header[9:], grade_count[9:], grade_pct[9:]):
        for cell in cells:
            cell.text = ""
    if grade_tail:
        grade_tail[0].text = ""

    student_comment_inserted = False
    assessment_rows[11].cells[0].add_paragraph("{{assessment_comment}}")

    for index, paragraph in enumerate(document.paragraphs):
        text = paragraph.text
        if "Student Feedback" in text and not student_comment_inserted:
            for candidate in reversed(document.paragraphs[max(0, index - 6) : index]):
                if not candidate.text.strip():
                    candidate.text = "{{student_results_comment}}"
                    student_comment_inserted = True
                    break

    _atomic_save(document, destination)


def normalize_all(base_dir: Path) -> None:
    normalize_course_spec_template(
        base_dir / "CourseSpec_Template_jinja.docx",
        base_dir / "backend" / "templates" / "CourseSpec_Template.docx",
    )
    normalize_course_report_template(
        base_dir / "CourseReport_Template_jinja.docx",
        base_dir / "backend" / "templates" / "CourseReport_Template.docx",
    )
