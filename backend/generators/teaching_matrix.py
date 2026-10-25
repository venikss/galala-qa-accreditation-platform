from __future__ import annotations

from backend.generators.common import clo_code, enforce_valid
from backend.generators.ooxml_helpers import (
    add_signature_lines,
    merge_vertical_cells,
    new_landscape_document,
    repeat_table_header,
    save_document,
    set_cell_text,
)
from backend.models.course_data import TEACHING_METHOD_KEYS, FullCourseData


def generate(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    prepared = enforce_valid(data, document_key="teaching-matrix")
    document = new_landscape_document(
        logo_bytes or b"",
        "Teaching & Learning Matrix",
        f"{prepared.course_info.course_name} | {prepared.course_info.course_code} | {prepared.course_info.semester} {prepared.course_info.academic_year}",
    )
    table = document.add_table(rows=2 + sum(len(topic.rows) for topic in prepared.teaching_matrix), cols=14)
    table.style = "Table Grid"
    from docx.shared import Inches
    from backend.generators.ooxml_helpers import set_column_width, set_table_fixed_layout
    set_table_fixed_layout(table)
    available = document.sections[0].page_width.inches - document.sections[0].left_margin.inches - document.sections[0].right_margin.inches
    set_column_width(table, 0, Inches(2.0))
    set_column_width(table, 1, Inches(0.7))
    for column in range(2, 14):
        set_column_width(table, column, Inches((available - 2.0 - 0.7) / 12))

    set_cell_text(table.cell(0, 0), "Topic", bold=True, shading="DDE6F6")
    set_cell_text(table.cell(0, 1), "CLO", bold=True, shading="DDE6F6")
    header_root = table.cell(0, 2)
    for column in range(3, 14):
        header_root = header_root.merge(table.cell(0, column))
    set_cell_text(header_root, "Teaching & Learning Methods", bold=True, shading="DDE6F6")
    repeat_table_header(table.rows[0])

    set_cell_text(table.cell(1, 0), "", shading="EEF3FA")
    set_cell_text(table.cell(1, 1), "", shading="EEF3FA")
    for index, header in enumerate(prepared.teaching_method_headers, start=2):
        set_cell_text(
            table.cell(1, index),
            header or f"Method {index - 1}",
            bold=True,
            font_size=8,
            shading="EEF3FA",
        )
    repeat_table_header(table.rows[1])

    row_pointer = 2
    for topic in prepared.teaching_matrix:
        topic_start_row = row_pointer
        for local_index, row in enumerate(topic.rows):
            set_cell_text(table.cell(row_pointer, 1), clo_code(prepared, row.clo_index), font_size=8)
            for offset, method_key in enumerate(TEACHING_METHOD_KEYS, start=2):
                set_cell_text(
                    table.cell(row_pointer, offset),
                    "\u2713" if row.methods.get(method_key) else "",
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
