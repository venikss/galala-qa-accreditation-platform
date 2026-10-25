from __future__ import annotations

from docx.shared import Pt

from backend.generators.common import QUESTION_TYPE_LABELS, clo_text, enforce_valid, examination_not_applicable
from backend.generators.ooxml_helpers import (
    add_signature_lines,
    merge_vertical_cells,
    new_landscape_document,
    repeat_table_header,
    save_document,
    set_cell_text,
)
from backend.models.course_data import FullCourseData


def generate(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    prepared = enforce_valid(data, document_key="blueprint-written")
    if examination_not_applicable(prepared):
        document = new_landscape_document(logo_bytes or b"", "Blueprint for Written Exams", f"{prepared.course_info.course_name} | {prepared.course_info.course_code}")
        document.add_paragraph(f"Not applicable: {prepared.course_report.delivery_status}")
        document.add_paragraph(prepared.course_report.not_applicable_reason)
        from backend.generators.ooxml_helpers import add_export_notice
        add_export_notice(document, prepared)
        return save_document(document)
    if prepared.examinations:
        return generate_examinations(prepared, logo_bytes)
    visible_topics = [
        topic
        for topic in prepared.blueprint_written
        if (topic.topic_title or "").strip()
        or any(
            clo_text(prepared, row.clo_index).strip()
            or (row.num_lectures or "").strip()
            or any((value or "").strip() for value in row.marks.values())
            or any((value or "").strip() for value in row.question_types.values())
            for row in topic.rows
        )
    ]
    document = new_landscape_document(
        logo_bytes or b"",
        "Blueprint for Written Exams",
        f"{prepared.course_info.course_name} | {prepared.course_info.course_code} | {prepared.course_info.semester} {prepared.course_info.academic_year}",
    )
    legend = document.add_paragraph("M: Mid-term; Q: Quiz; F: Final")
    legend.runs[0].font.name = "Times New Roman"
    legend.runs[0].font.size = Pt(9)

    table = document.add_table(rows=2 + sum(len(topic.rows) for topic in visible_topics), cols=15)
    table.style = "Table Grid"
    from docx.shared import Inches
    from backend.generators.ooxml_helpers import set_column_width, set_table_fixed_layout
    set_table_fixed_layout(table)
    available = document.sections[0].page_width.inches - document.sections[0].left_margin.inches - document.sections[0].right_margin.inches
    set_column_width(table, 0, Inches(1.6))
    set_column_width(table, 1, Inches(2.4))
    for column in range(2, 15):
        set_column_width(table, column, Inches((available - 1.6 - 2.4) / 13))

    set_cell_text(table.cell(0, 0), "Topic", bold=True, shading="DDE6F6")
    set_cell_text(table.cell(0, 1), "CLO", bold=True, shading="DDE6F6")
    set_cell_text(table.cell(0, 2), "No. of Lectures", bold=True, font_size=8, shading="DDE6F6")
    marks_root = table.cell(0, 3)
    for column in range(4, 6):
        marks_root = marks_root.merge(table.cell(0, column))
    set_cell_text(marks_root, "Marks", bold=True, shading="DDE6F6")
    question_root = table.cell(0, 6)
    for column in range(7, 15):
        question_root = question_root.merge(table.cell(0, column))
    set_cell_text(question_root, "Question Types", bold=True, shading="DDE6F6")
    repeat_table_header(table.rows[0])

    headers = ["", "", "", "M", "Q", "F"] + [label for _, label in QUESTION_TYPE_LABELS]
    for index, header in enumerate(headers):
        set_cell_text(table.cell(1, index), header, bold=True, font_size=7, shading="EEF3FA")
    repeat_table_header(table.rows[1])

    row_pointer = 2
    for topic in visible_topics:
        topic_start_row = row_pointer
        for local_index, row in enumerate(topic.rows):
            set_cell_text(table.cell(row_pointer, 1), clo_text(prepared, row.clo_index), align="left", font_size=8)
            set_cell_text(table.cell(row_pointer, 2), row.num_lectures, font_size=8)
            set_cell_text(table.cell(row_pointer, 3), row.marks.get("m", ""), font_size=8)
            set_cell_text(table.cell(row_pointer, 4), row.marks.get("q", ""), font_size=8)
            set_cell_text(table.cell(row_pointer, 5), row.marks.get("f", ""), font_size=8)
            for offset, (key, _) in enumerate(QUESTION_TYPE_LABELS, start=6):
                set_cell_text(
                    table.cell(row_pointer, offset),
                    "\u2713" if row.question_types.get(key) else "",
                    font_size=10,
                    font_name="Segoe UI Symbol",
                )
            row_pointer += 1
        if row_pointer == topic_start_row:
            continue
        merge_vertical_cells(
            table,
            0,
            topic_start_row,
            row_pointer - 1,
            text=topic.topic_title,
            align="left",
            font_size=8,
        )

    add_signature_lines(
        document,
        ["Course Director", "Head of Division", "Head of Department", "Date of Approval"],
    )
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, prepared)
    return save_document(document)


def generate_examinations(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    """Render every examination's structured alignment without truncating questions."""
    document = new_landscape_document(logo_bytes or b"", "Blueprint for Written Exams", f"{data.course_info.course_name} | {data.course_info.course_code} | {data.course_info.semester} {data.course_info.academic_year}")
    topics = {t.id: t.topic for t in data.schedule}
    clos = {c.id: f"{c.clo_code}: {c.clo_text}" for c in data.clos}
    activities = {a.key: a for a in data.assessments}
    for exam in data.examinations:
        document.add_heading(exam.get("title", "Examination"), level=2)
        activity = activities.get(exam.get("assessment_key"))
        document.add_paragraph(f"Date: {exam.get('date', '')} | Duration: {exam.get('duration_minutes', '')} minutes | Policy: {exam.get('policy_reference', '')}")
        if activity:
            document.add_paragraph(f"Assessment: {activity.label} | Maximum marks: {activity.max_marks or activity.marks} | Course weighting: {activity.percentage}%")
        table = document.add_table(rows=1, cols=6)
        table.style = "Table Grid"
        for cell, title in zip(table.rows[0].cells, ["Question", "Topic", "CLOs", "Marks", "Question format", "Cognitive level"]):
            set_cell_text(cell, title, bold=True, shading="DDE6F6", font_size=9)
        repeat_table_header(table.rows[0])
        for question in exam.get("questions", []):
            values = [question.get("identifier", ""), topics.get(question.get("topic_id"), ""), "; ".join(clos.get(x, x) for x in question.get("clo_ids", [])), str(question.get("marks", "")), question.get("format", ""), question.get("cognitive_level", "")]
            for cell, value in zip(table.add_row().cells, values):
                set_cell_text(cell, value, font_size=9, align="left")
        document.add_paragraph(f"Total question marks: {sum(float(q.get('marks') or 0) for q in exam.get('questions', [])):g}")
    add_signature_lines(document, ["Course Director", "Independent Examination Reviewer", "Date of Approval"])
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, data)
    return save_document(document)
