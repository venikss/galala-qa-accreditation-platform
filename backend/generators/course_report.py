from __future__ import annotations

import io
from pathlib import Path

from backend.generators.common import REPORT_ASSESSMENT_LABELS, enforce_valid, report_clo_text
from backend.generators.ooxml_helpers import remove_paragraph, remove_table, save_document, set_run_font_name, simplify_template_document
from backend.generators.template_filler import fill_template
from backend.models.course_data import GRADE_KEYS, FullCourseData
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "CourseReport_Template.docx"
ASSESSMENT_COMMENT_LABEL = (
    "Comment on the procedures and rules of student assessment that have been "
    "implemented (e.g. examination committees, exam paper review, blueprints, ....), "
    "and the rules for passing the course:"
)
STUDENT_RESULTS_COMMENT_LABEL = (
    "Commenting on student results, analyzing student performance "
    "(including factors that affected the results if any), and comparing "
    "them with the results of the previous year:"
)


def build_mapping(data: FullCourseData) -> dict[str, str]:
    report = data.course_report
    mapping: dict[str, str] = {
        "academic_year": data.course_info.academic_year,
        "semester": data.course_info.semester,
        "course_name": data.course_info.course_name,
        "course_code": data.course_info.course_code,
        "department": data.course_info.department,
        "credit_total": data.course_info.credit_total,
        "course_type": data.course_info.course_type,
        "academic_level": data.course_info.academic_level,
        "academic_program": data.course_info.academic_program,
        "faculty": data.course_info.faculty,
        "university": data.course_info.university,
        "coordinator_name": data.course_info.coordinator_name,
        "approval_attachment": data.course_info.approval_attachment,
        "approval_date": data.course_info.approval_date,
        "ta_part_time": report.ta_part_time,
        "ta_full_time": report.ta_full_time,
        "staff_part_time": report.staff_part_time,
        "staff_full_time": report.staff_full_time,
        "teaching_notes": report.teaching_notes,
        "hours_other": report.teaching_hours.other,
        "hours_self_learning": report.teaching_hours.self_learning,
        "hours_field": report.teaching_hours.field,
        "hours_training": report.teaching_hours.training,
        "hours_theoretical": report.teaching_hours.theoretical,
        "hours_weeks": report.teaching_hours.weeks,
        "teaching_hours_notes": report.teaching_hours_notes,
        "assessment_comment": report.assessment_comment,
        "students_started": report.students_started,
        "students_completed": report.students_completed,
        "students_absent": report.students_absent,
        "students_passed": report.students_passed,
        "pct_success": report.pct_success,
        "students_failed": report.students_failed,
        "pct_failure": report.pct_failure,
        "student_results_comment": report.student_results_comment,
        "feedback_means": report.feedback_means,
        "feedback_timing": report.feedback_timing,
        "feedback_count": report.feedback_count,
        "feedback_percentage": report.feedback_percentage,
        "satisfaction_points": report.satisfaction_points,
        "dissatisfaction_points": report.dissatisfaction_points,
        "instructors_reflection": report.instructors_reflection,
        "course_enhancement": report.course_enhancement,
    }
    for key in REPORT_ASSESSMENT_LABELS:
        mapping[f"ra_{key}_date"] = ""
        mapping[f"ra_{key}_marks"] = ""
        mapping[f"ra_{key}_questions"] = ""
        mapping[f"ra_{key}_clos"] = ""
    for index, instructor in enumerate(report.instructors, start=1):
        mapping[f"instr_{index}_name"] = instructor.name
        mapping[f"instr_{index}_specialty"] = instructor.specialty
        mapping[f"instr_{index}_degree"] = instructor.degree
        mapping[f"instr_{index}_dept"] = instructor.department
    for assessment in report.assessments:
        mapping[f"ra_{assessment.key}_date"] = assessment.date
        mapping[f"ra_{assessment.key}_marks"] = assessment.marks
        mapping[f"ra_{assessment.key}_questions"] = assessment.questions
        mapping[f"ra_{assessment.key}_clos"] = report_clo_text(data, assessment.clo_indexes)
    for key in GRADE_KEYS:
        mapping[f"grade_{key}_count"] = report.grade_counts.get(key, "")
        mapping[f"grade_{key}_pct"] = report.grade_pcts.get(key, "")
    for index, row in enumerate(report.dev_plan, start=1):
        mapping[f"dev_{index}_points"] = row.points
        mapping[f"dev_{index}_actions"] = row.actions
        mapping[f"dev_{index}_methods"] = row.methods
        mapping[f"dev_{index}_notes"] = row.notes
    return mapping


def _clear_row(cells) -> None:
    for cell in cells:
        cell.text = ""


def _set_cell_text_like(cell, text: str, source_cell, *, font_name: str | None = None) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    source_paragraph = source_cell.paragraphs[0] if source_cell.paragraphs else None
    if source_paragraph is not None:
        paragraph.alignment = source_paragraph.alignment

    run = paragraph.add_run(text)
    if source_paragraph is None:
        return

    source_run = next((candidate for candidate in source_paragraph.runs if candidate.text.strip()), None)
    if source_run is None:
        return

    run.bold = source_run.bold
    run.italic = source_run.italic
    run.underline = source_run.underline
    if source_run.font.size is not None:
        run.font.size = source_run.font.size
    if font_name:
        set_run_font_name(run, font_name)
    elif source_run.font.name:
        set_run_font_name(run, source_run.font.name)


def repair_grade_distribution_table(document: Document) -> None:
    labels = ["A+", "A", "B+", "B", "C+", "C", "D+", "D"]
    for table in document.tables:
        if not table.rows or not table.rows[0].cells:
            continue
        if table.rows[0].cells[0].text.strip() != "Student Assessment Results":
            continue
        if len(table.rows) < 10:
            return

        grade_header = table.rows[7].cells
        grade_count = table.rows[8].cells
        grade_pct = table.rows[9].cells
        success_label = table.rows[5].cells
        success_value = table.rows[6].cells
        failure_total_label = table.rows[11].cells
        failure_total_value = table.rows[12].cells
        failure_pct_value = table.rows[13].cells

        success_percent = success_value[0].text.strip() if success_value else ""
        failed_total = failure_total_value[0].text.strip() if failure_total_value else ""
        failure_percent = failure_pct_value[0].text.strip() if failure_pct_value else ""

        if len(success_label) > 4:
            success_label[4].text = success_percent
        if len(failure_total_label) > 4:
            failure_total_label[4].text = failed_total
        if failure_total_value:
            _set_cell_text_like(
                failure_total_value[0],
                "Percentage of failure (for the total number of students who took the final exam)",
                failure_total_label[0],
                font_name="Arial Body",
            )
        if len(failure_total_value) > 4:
            failure_total_value[4].text = failure_percent
        _clear_row(success_value)
        _clear_row(failure_pct_value)

        if grade_header:
            grade_header[0].text = "Grade"
        if grade_count:
            grade_count[0].text = "Number of students"
        if grade_pct:
            grade_pct[0].text = "Percentage"

        for index, label in enumerate(labels, start=1):
            if index < len(grade_header):
                grade_header[index].text = label
        for extras in (grade_header[9:], grade_count[9:], grade_pct[9:]):
            for cell in extras:
                cell.text = ""
        return


def repair_assessment_methods_table(document: Document, assessment_comment: str) -> None:
    for table in document.tables:
        if not table.rows or len(table.rows[0].cells) < 5:
            continue
        if table.rows[0].cells[0].text.strip() != "Student Assessment Methods that have been Implemented":
            continue
        if len(table.rows) < 12:
            return

        comment_row = table.rows[11].cells
        comment_text = assessment_comment.strip()
        if comment_row:
            comment_row[0].text = ""
            label_paragraph = comment_row[0].paragraphs[0]
            label_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            label_paragraph.paragraph_format.space_before = Pt(0)
            label_paragraph.paragraph_format.space_after = Pt(4)
            label_run = label_paragraph.add_run(ASSESSMENT_COMMENT_LABEL)
            label_run.bold = True
            label_run.font.size = Pt(11)
            set_run_font_name(label_run, "Arial Body")

            comment_paragraph = comment_row[0].add_paragraph()
            comment_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            comment_paragraph.paragraph_format.space_before = Pt(0)
            comment_paragraph.paragraph_format.space_after = Pt(0)
            comment_run = comment_paragraph.add_run(comment_text)
            comment_run.font.size = Pt(11)
            set_run_font_name(comment_run, "Arial Body")
        return


def repair_dev_plan_table(document: Document) -> None:
    for table in document.tables:
        if not table.rows or len(table.rows[0].cells) < 2:
            continue
        header_cells = table.rows[0].cells
        if header_cells[0].text.strip() != "No.":
            continue
        if "Points that need" not in header_cells[1].text:
            continue

        visible_index = 1
        for row in table.rows[1:]:
            if len(row.cells) < 5:
                continue
            has_content = any(cell.text.strip() for cell in row.cells[1:5])
            if not has_content:
                row.cells[0].text = ""
                continue
            _set_cell_text_like(row.cells[0], str(visible_index), row.cells[1], font_name="Arial Body")
            visible_index += 1
        return


def repair_student_results_comment_section(document: Document, student_results_comment: str) -> None:
    comment_text = student_results_comment.strip()
    if not comment_text:
        return

    results_table = next(
        (
            table
            for table in document.tables
            if table.rows and table.rows[0].cells and table.rows[0].cells[0].text.strip() == "Student Assessment Results"
        ),
        None,
    )
    if results_table is not None and len(results_table.rows) >= 14:
        comment_cell = results_table.rows[13].cells[0]
        comment_cell.text = ""

        label_paragraph = comment_cell.paragraphs[0]
        label_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        label_paragraph.paragraph_format.space_before = Pt(0)
        label_paragraph.paragraph_format.space_after = Pt(4)
        label_run = label_paragraph.add_run(STUDENT_RESULTS_COMMENT_LABEL)
        label_run.bold = True
        label_run.font.size = Pt(11)
        set_run_font_name(label_run, "Arial Body")

        comment_paragraph = comment_cell.add_paragraph()
        comment_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        comment_paragraph.paragraph_format.space_before = Pt(0)
        comment_paragraph.paragraph_format.space_after = Pt(0)
        comment_run = comment_paragraph.add_run(comment_text)
        comment_run.font.size = Pt(11)
        set_run_font_name(comment_run, "Arial Body")

    for paragraph in list(document.paragraphs):
        if paragraph.text.strip() in {STUDENT_RESULTS_COMMENT_LABEL, comment_text}:
            remove_paragraph(paragraph)


def rebuild_dynamic_report_sections(document: Document, data: FullCourseData) -> None:
    """Extend supplied report tables for v2 without omitting custom activities."""
    if data.version == "1":
        return
    for table in document.tables:
        if not table.rows:
            continue
        if table.rows[0].cells[0].text.strip() == "Student Assessment Methods that have been Implemented":
            while len(table.rows) > 2:
                table.rows[-1]._tr.getparent().remove(table.rows[-1]._tr)
            for activity in data.assessments:
                if activity.archived:
                    continue
                report = next((r for r in data.course_report.assessments if r.key in {activity.key, "projects" if activity.key == "assignments" else activity.key}), None)
                values = [activity.label, activity.timing, activity.max_marks or activity.marks, report.questions if report else "", report_clo_text(data, report.clo_indexes) if report else "; ".join(c.clo_text for c in data.clos if c.id in activity.clo_ids)]
                for cell, value in zip(table.add_row().cells, values):
                    cell.text = value
            cells = table.add_row().cells
            merged = cells[0]
            for cell in cells[1:]:
                merged = merged.merge(cell)
            merged.text = ASSESSMENT_COMMENT_LABEL + "\n" + data.course_report.assessment_comment
    # The source template has four instructor/plan slots. Preserve all additional
    # rows in a clearly titled continuation rather than silently dropping them.
    for title, headers, rows in [
        ("Additional course instructors", ["Name", "Specialty", "Degree", "Department"], [[i.name, i.specialty, i.degree, i.department] for i in data.course_report.instructors[4:]]),
        ("Additional improvement actions", ["Point", "Action", "Implementation", "Notes"], [[r.points, r.actions, r.methods, r.notes] for r in data.course_report.dev_plan[4:]]),
    ]:
        if not rows:
            continue
        document.add_heading(title, level=2)
        table = document.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        for cell, value in zip(table.rows[0].cells, headers):
            cell.text = value
        for values in rows:
            for cell, value in zip(table.add_row().cells, values):
                cell.text = value
    if data.course_report.delivery_status != "delivered":
        document.add_paragraph(f"Delivery status: {data.course_report.delivery_status} | Rationale: {data.course_report.not_applicable_reason}")
    actions = (getattr(data, 'export_context', None) or {}).get('actions', [])
    if actions:
        document.add_heading('Linked improvement actions', level=2)
        table = document.add_table(rows=1, cols=5)
        table.style = 'Table Grid'
        for cell, value in zip(table.rows[0].cells, ['Action', 'Responsible owner', 'Deadline', 'Status', 'Impact / follow-up']):
            cell.text = value
        for action in actions:
            values = [action.get('title', action.get('action', '')), str(action.get('owner_name') or 'Unassigned'), str(action.get('due_date', action.get('deadline', ''))), str(action.get('status', '')), str(action.get('impact_notes', action.get('impact', '')))]
            for cell, value in zip(table.add_row().cells, values):
                cell.text = str(value or '')


def generate(data: FullCourseData, logo_bytes: bytes | None = None) -> bytes:
    prepared = enforce_valid(data, document_key="course-report")
    content = fill_template(TEMPLATE_PATH, build_mapping(prepared))
    document = Document(io.BytesIO(content))
    if document.tables:
        first_row = document.tables[0].rows[0].cells if document.tables[0].rows else []
        if len(first_row) >= 4 and first_row[0].text.strip() == "Academic Year" and first_row[2].text.strip() == "Semester":
            remove_table(document.tables[0])
    repair_assessment_methods_table(document, prepared.course_report.assessment_comment)
    repair_grade_distribution_table(document)
    repair_student_results_comment_section(document, prepared.course_report.student_results_comment)
    repair_dev_plan_table(document)
    rebuild_dynamic_report_sections(document, prepared)
    simplify_template_document(
        document,
        logo_bytes=logo_bytes or b"",
        title="Course Report",
        metadata_lines=[f"Academic Year: {prepared.course_info.academic_year} | Semester: {prepared.course_info.semester}"],
    )
    from backend.generators.ooxml_helpers import add_export_notice
    add_export_notice(document, prepared)
    return save_document(document)
