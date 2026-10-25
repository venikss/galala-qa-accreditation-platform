from __future__ import annotations

from backend.generators.common import ASSESSMENT_COLUMN_LABELS, clo_text, enforce_valid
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
    prepared = enforce_valid(data, document_key="assessment-matrix")
    visible_topics = [
        topic
        for topic in prepared.assessment_matrix
        if (topic.topic_title or "").strip()
        or any(
            clo_text(prepared, row.clo_index).strip() or any((value or "").strip() for value in row.values.values())
            for row in topic.rows
        )
    ]
    document = new_landscape_document(
        logo_bytes or b"",
        "Assessment Matrix",
        f"{prepared.course_info.course_name} | {prepared.course_info.course_code} | {prepared.course_info.semester} {prepared.course_info.academic_year}",
    )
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
    written_root = table.cell(0, 2)
    for column in range(3, 11):
        written_root = written_root.merge(table.cell(0, column))
    set_cell_text(written_root, "Written Exams", bold=True, shading="DDE6F6")
    set_cell_text(table.cell(0, 11), "Practical / Clinical", bold=True, font_size=8, shading="DDE6F6")
    set_cell_text(table.cell(0, 12), "Oral", bold=True, shading="DDE6F6")
    set_cell_text(table.cell(0, 13), "Assignment / Project", bold=True, font_size=8, shading="DDE6F6")
    set_cell_text(table.cell(0, 14), "Requirements", bold=True, font_size=8, shading="DDE6F6")
    repeat_table_header(table.rows[0])

    set_cell_text(table.cell(1, 0), "", shading="EEF3FA")
    set_cell_text(table.cell(1, 1), "", shading="EEF3FA")
    for index, (_, label) in enumerate(ASSESSMENT_COLUMN_LABELS, start=2):
        set_cell_text(table.cell(1, index), label, bold=True, font_size=7, shading="EEF3FA")
    repeat_table_header(table.rows[1])

    row_pointer = 2
    for topic in visible_topics:
        topic_start_row = row_pointer
        for local_index, row in enumerate(topic.rows):
            set_cell_text(table.cell(row_pointer, 1), clo_text(prepared, row.clo_index), align="left", font_size=8)
            for column, (key, _) in enumerate(ASSESSMENT_COLUMN_LABELS, start=2):
                set_cell_text(
                    table.cell(row_pointer, column),
                    "\u2713" if row.values.get(key) else "",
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
