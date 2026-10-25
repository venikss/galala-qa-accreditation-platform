from __future__ import annotations

from docx.shared import Inches

from backend.generators.common import (
    course_matrix_columns_for_program,
    course_matrix_groups_for_program,
    enforce_valid,
)
from backend.generators.ooxml_helpers import (
    add_signature_lines,
    new_landscape_document,
    repeat_table_header,
    save_document,
    set_column_width,
    set_cell_text,
    set_table_fixed_layout,
)
from backend.models.course_data import FullCourseData


def generate(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    prepared = enforce_valid(data, document_key="course-matrix")
    if any(row.clo_ids for row in prepared.course_matrix):
        return generate_clo_matrix(prepared, logo_bytes)
    title = "Course Matrix: Course Content and ILO's"
    subtitle = (
        f"{prepared.course_info.course_name} | {prepared.course_info.course_code} | "
        f"{prepared.course_info.semester} {prepared.course_info.academic_year}"
    )
    groups = course_matrix_groups_for_program(prepared.course_info.academic_program)
    columns = course_matrix_columns_for_program(prepared.course_info.academic_program)

    document = new_landscape_document(logo_bytes or b"", title, subtitle)
    section = document.sections[0]
    section.left_margin = Inches(0.35)
    section.right_margin = Inches(0.35)

    table = document.add_table(rows=3 + len(prepared.course_matrix), cols=2 + len(columns))
    table.style = "Table Grid"
    set_table_fixed_layout(table)

    available_width = section.page_width.inches - section.left_margin.inches - section.right_margin.inches
    week_width = Inches(0.5)
    topic_width = Inches(1.75)
    ilo_width = Inches(max((available_width - 0.5 - 1.75) / max(len(columns), 1), 0.25))
    set_column_width(table, 0, week_width)
    set_column_width(table, 1, topic_width)
    for column_index in range(2, 2 + len(columns)):
        set_column_width(table, column_index, ilo_width)

    set_cell_text(table.cell(0, 0), "Week", bold=True, shading="DDE6F6")
    set_cell_text(table.cell(0, 1), "Topic", bold=True, shading="DDE6F6")
    merge_root = table.cell(0, 2)
    for col in range(3, 2 + len(columns)):
        merge_root = merge_root.merge(table.cell(0, col))
    set_cell_text(merge_root, "Intended Learning Outcomes", bold=True, shading="DDE6F6")
    repeat_table_header(table.rows[0])

    col_index = 2
    for group_name, group_columns in groups:
        cell = table.cell(1, col_index)
        for merge_index in range(col_index + 1, col_index + len(group_columns)):
            cell = cell.merge(table.cell(1, merge_index))
        set_cell_text(cell, group_name, bold=True, font_size=7, shading="EEF3FA")
        col_index += len(group_columns)
    repeat_table_header(table.rows[1])

    set_cell_text(table.cell(2, 0), "", shading="EEF3FA")
    set_cell_text(table.cell(2, 1), "", shading="EEF3FA")
    for index, (_, label) in enumerate(columns, start=2):
        set_cell_text(table.cell(2, index), label, bold=True, font_size=7, shading="EEF3FA")
    repeat_table_header(table.rows[2])

    for row_index, row in enumerate(prepared.course_matrix, start=3):
        set_cell_text(table.cell(row_index, 0), str(row.week), font_size=8)
        set_cell_text(table.cell(row_index, 1), row.topic, align="left", font_size=8)
        for col_offset, (code, label) in enumerate(columns, start=2):
            set_cell_text(
                table.cell(row_index, col_offset),
                "\u2713" if code and row.ilos.get(code) else (label if code is None else ""),
                font_size=10 if code else 8,
                font_name="Segoe UI Symbol" if code else "Times New Roman",
            )

    add_signature_lines(
        document,
        ["Course Director", "Head of Division", "Head of Department", "Date of Approval"],
    )
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, prepared)
    return save_document(document)


def generate_clo_matrix(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    document = new_landscape_document(logo_bytes or b"", "Course Matrix: Topic–CLO Coverage", f"{data.course_info.course_name} | {data.course_info.course_code} | {data.course_info.semester} {data.course_info.academic_year}")
    document.add_paragraph("Topic–PLO coverage is derived through the explicit CLO–PLO links. Coverage does not establish attainment. Explicit reference-standard mappings are retained separately.")
    lookup = {c.id: c for c in data.clos}
    table = document.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    for cell, title in zip(table.rows[0].cells, ["Week", "Topic", "Explicit CLOs", "Derived PLOs"]):
        set_cell_text(cell, title, bold=True, shading="DDE6F6")
    repeat_table_header(table.rows[0])
    for row in data.course_matrix:
        if not row.topic.strip():
            continue
        links = [lookup[k] for k in row.clo_ids if k in lookup]
        plos = sorted({p.get("code", "") for c in links for p in (c.plo_links or [{"code": c.po_code}])} - {""})
        for cell, value in zip(table.add_row().cells, [str(row.week), row.topic, "; ".join(f"{c.clo_code}: {c.clo_text}" for c in links), "; ".join(plos)]):
            set_cell_text(cell, value, font_size=9, align="left")
    explicit = [r for r in data.course_matrix if any(r.ilos.values())]
    if explicit:
        document.add_heading("Explicit program/reference-standard mappings", level=2)
        table = document.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        for cell, title in zip(table.rows[0].cells, ["Week", "Topic", "Explicit codes"]):
            set_cell_text(cell, title, bold=True)
        for row in explicit:
            for cell, value in zip(table.add_row().cells, [str(row.week), row.topic, ", ".join(k.upper() for k, v in row.ilos.items() if v)]):
                set_cell_text(cell, value, align="left", font_size=9)
    add_signature_lines(document, ["Course Director", "Head of Department", "Date of Approval"])
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, data)
    return save_document(document)
