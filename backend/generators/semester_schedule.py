"""Manual Semester Schedule rendered into the existing course package folder."""
from backend.generators.ooxml_helpers import new_landscape_document, repeat_table_header, save_document, set_cell_text


def generate(data, logo_bytes=None):
    document = new_landscape_document(logo_bytes or b'', 'Semester Schedule', f'{data.course_info.course_name} | {data.course_info.course_code} | {data.course_info.semester} {data.course_info.academic_year}')
    document.add_paragraph('Weekly Schedule describes teaching topics and hours. Semester Schedule records when and where sessions take place.')
    table = document.add_table(rows=1, cols=6)
    table.style = 'Table Grid'
    for cell, value in zip(table.rows[0].cells, ['Day', 'Start time', 'End time', 'Room', 'Section', 'Instructor']):
        set_cell_text(cell, value, bold=True, shading='DDE6F6')
    repeat_table_header(table.rows[0])
    for row in data.timetable:
        for cell, field in zip(table.add_row().cells, ['day', 'start_time', 'end_time', 'room', 'section', 'instructor']):
            set_cell_text(cell, str(row.get(field, '')), font_size=10)
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, data)
    return save_document(document)
