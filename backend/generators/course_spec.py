from __future__ import annotations

import io
from pathlib import Path

from backend.generators.common import ASSESSMENT_METHOD_LABELS, enforce_valid
from backend.generators.ooxml_helpers import remove_paragraph, save_document, simplify_template_document
from backend.generators.template_filler import fill_template
from backend.models.course_data import FullCourseData
from docx import Document
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.shared import Pt
from docx.table import Table

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "CourseSpec_Template.docx"


def build_mapping(data: FullCourseData) -> dict[str, str]:
    mapping: dict[str, str] = {
        "course_name": data.course_info.course_name,
        "course_code": data.course_info.course_code,
        "department": data.course_info.department,
        "credit_theoretical": data.course_info.credit_theoretical,
        "credit_practical": data.course_info.credit_practical,
        "credit_other": data.course_info.credit_other,
        "credit_total": data.course_info.credit_total,
        "course_type": data.course_info.course_type,
        "academic_level": data.course_info.academic_level,
        "academic_program": data.course_info.academic_program,
        "faculty": data.course_info.faculty,
        "university": data.course_info.university,
        "coordinator_name": data.course_info.coordinator_name,
        "approval_date": data.course_info.approval_date,
        "approval_attachment": data.course_info.approval_attachment,
        "course_overview": data.course_info.course_overview,
        "main_reference": data.resources.main_reference,
        "other_references": data.resources.other_references,
        "electronic_sources": data.resources.electronic_sources,
        "learning_platform": data.resources.learning_platform,
        "other_resources": data.resources.other_resources,
        "devices": data.resources.devices,
        "supplies": data.resources.supplies,
        "electronic_programs": data.resources.electronic_programs,
        "skill_labs": data.resources.skill_labs,
        "virtual_labs": data.resources.virtual_labs,
        "other_facilities": data.resources.other_facilities,
    }
    for index, clo in enumerate(data.clos, start=1):
        mapping[f"clo_{index}_po_code"] = clo.po_code
        mapping[f"clo_{index}_po_text"] = clo.po_text
        mapping[f"clo_{index}_code"] = clo.clo_code
        mapping[f"clo_{index}_text"] = clo.clo_text
    for index, week in enumerate(data.schedule, start=1):
        mapping[f"week_{index}_topic"] = week.topic
        mapping[f"week_{index}_total_hours"] = week.total_weekly_hours
        mapping[f"week_{index}_theoretical"] = week.theoretical_hours
        mapping[f"week_{index}_training"] = week.training_hours
        mapping[f"week_{index}_self_learning"] = week.self_learning_hours
        mapping[f"week_{index}_other"] = week.other_hours
    return mapping


def assessment_table(document: Document) -> Table:
    for table in document.tables:
        if table.rows and table.rows[0].cells and table.rows[0].cells[1].text.strip() == "Assessment Methods *":
            return table
    raise ValueError("Assessment table not found in Course Specification template")


def clo_table(document: Document) -> Table:
    for table in document.tables:
        if len(table.rows) >= 2 and len(table.rows[1].cells) >= 4:
            header = [cell.text.strip() for cell in table.rows[1].cells[:4]]
            if header == ["Code", "Text", "Code", "Text"]:
                return table
    raise ValueError("CLO table not found in Course Specification template")


def resources_table(document: Document) -> Table:
    for table in document.tables:
        if not table.rows or len(table.rows[0].cells) < 3:
            continue
        if table.rows[0].cells[0].text.strip() == "Learning resources (books, scientific references, etc.) *":
            return table
    raise ValueError("Resources table not found in Course Specification template")


def rebuild_clo_table(table: Table, data: FullCourseData) -> None:
    while len(table.rows) > 2:
        table.rows[-1]._tr.getparent().remove(table.rows[-1]._tr)

    for clo in data.clos:
        cells = table.add_row().cells
        cells[0].text = "; ".join(p.get("code", "") for p in clo.plo_links) if clo.plo_links else clo.po_code
        cells[1].text = "\n".join(p.get("text", "") for p in clo.plo_links) if clo.plo_links else clo.po_text
        cells[2].text = clo.clo_code
        cells[3].text = clo.clo_text


def rebuild_assessment_table(table: Table, data: FullCourseData) -> None:
    while len(table.rows) > 1:
        table.rows[-1]._tr.getparent().remove(table.rows[-1]._tr)

    for index, assessment in enumerate((a for a in data.assessments if not a.archived), start=1):
        row = table.add_row().cells
        row[0].text = str(index)
        row[1].text = assessment.label + (f": {assessment.other_description}" if assessment.category == "other" and assessment.other_description else "")
        row[2].text = assessment.timing
        row[3].text = assessment.max_marks or assessment.marks
        row[4].text = assessment.percentage


def rebuild_schedule_table(document: Document, data: FullCourseData) -> None:
    table = next((t for t in document.tables if t.rows and "Number" in t.rows[0].cells[0].text and "Week" in t.rows[0].cells[0].text), None)
    if table is None:
        raise ValueError("Weekly Schedule table not found in Course Specification template")
    while len(table.rows) > 2:
        table.rows[-1]._tr.getparent().remove(table.rows[-1]._tr)
    for week in data.schedule:
        values = [str(week.week), week.topic, week.total_weekly_hours, week.theoretical_hours, week.training_hours, week.self_learning_hours, week.other_hours]
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = value


def teaching_methods_lines(data: FullCourseData) -> list[str]:
    used_methods: list[str] = []
    for index, header in enumerate(data.teaching_method_headers, start=1):
        method_key = f"m{index}"
        if any(row.methods.get(method_key) for topic in data.teaching_matrix for row in topic.rows):
            used_methods.append((header or f"Method {index}").strip())

    if not used_methods:
        return ["Teaching methods are defined in the Teaching Matrix."]
    if len(used_methods) <= 5:
        return used_methods
    return [*used_methods[:4], ", ".join(used_methods[4:])]


def rebuild_teaching_methods_section(document: Document, data: FullCourseData) -> None:
    start_index = next(
        (index for index, paragraph in enumerate(document.paragraphs) if paragraph.text.strip() == "Teaching and Learning Methods"),
        None,
    )
    end_index = next(
        (index for index, paragraph in enumerate(document.paragraphs) if paragraph.text.strip() == "Course Schedule"),
        None,
    )
    if start_index is None or end_index is None or end_index <= start_index:
        raise ValueError("Teaching and Learning Methods section not found in Course Specification template")

    placeholders = document.paragraphs[start_index + 1 : end_index]
    lines = teaching_methods_lines(data)

    if not placeholders:
        raise ValueError("Teaching methods placeholder lines not found in Course Specification template")

    for paragraph, line in zip(placeholders, lines):
        paragraph.text = line

    for paragraph in placeholders[len(lines) :]:
        remove_paragraph(paragraph)


def center_resources_value_column(table: Table) -> None:
    for row in table.rows:
        if len(row.cells) < 3:
            continue
        value_cell = row.cells[2]
        if not value_cell.text.strip():
            continue
        for paragraph in value_cell.paragraphs:
            paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER


def remove_instructional_notes(document: Document) -> None:
    notes = {
        "* The methods mentioned are examples, the organization may add and/or delete",
        "* The list mentioned is an example, the institution may add and/or delete depending on the nature of the course",
    }
    for paragraph in list(document.paragraphs):
        if paragraph.text.strip() in notes:
            remove_paragraph(paragraph)


def add_spacing_before_assessment_section(document: Document) -> None:
    target = next(
        (
            paragraph
            for paragraph in document.paragraphs
            if paragraph.text.strip() == "Methods of students’ assessment"
        ),
        None,
    )
    if target is None:
        raise ValueError("Assessment section heading not found in Course Specification template")
    target.paragraph_format.space_before = Pt(12)


def generate(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    prepared = enforce_valid(data, document_key="course-spec")
    content = fill_template(TEMPLATE_PATH, build_mapping(prepared))
    document = Document(io.BytesIO(content))
    rebuild_clo_table(clo_table(document), prepared)
    rebuild_assessment_table(assessment_table(document), prepared)
    rebuild_schedule_table(document, prepared)
    rebuild_teaching_methods_section(document, prepared)
    center_resources_value_column(resources_table(document))
    remove_instructional_notes(document)
    add_spacing_before_assessment_section(document)
    simplify_template_document(
        document,
        logo_bytes=logo_bytes or b"",
        title="Course Specification",
        metadata_lines=[f"Academic Year: {prepared.course_info.academic_year}"],
    )
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, prepared)
    return save_document(document)
