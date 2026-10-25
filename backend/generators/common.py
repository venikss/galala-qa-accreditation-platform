from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional, TypedDict

from fastapi import HTTPException, UploadFile

from backend.models.course_data import (
    DEFAULT_TEACHING_METHOD_HEADERS,
    GRADE_KEYS,
    FullCourseData,
)

ASSESSMENT_METHOD_LABELS = {
    "exam1": "Exam 1 written (Semester work)",
    "exam2": "Exam 2 (Semester work)",
    "midterm": "Midterm exam",
    "final_written": "Final Written Exam",
    "final_practical": "Final Practical/Clinical Exam",
    "final_oral": "Final Oral Exam",
    "assignments": "Assignments / Project / Portfolio / Logbook",
    "field_training": "Field training",
    "other": "Other (Mention)",
}

REPORT_ASSESSMENT_LABELS = {
    "exam1": "Exam (1) Semester work",
    "exam2": "Exam (2) Semester work",
    "midterm": "Midterm exam",
    "final_practical": "Final Practical Exam",
    "final_oral": "Final Oral Exam",
    "final_written": "Final written exam",
    "field_training": "Field training",
    "projects": "Projects / Assignments / Portfolio / Logbook",
    "other": "Other",
}
DEFAULT_ASSESSMENT_TIMINGS = {
    "exam1": "Week 5",
    "exam2": "Week 8",
    "midterm": "Week 10",
    "final_written": "Final exam period",
    "final_practical": "Final exam period",
    "final_oral": "Final exam period",
    "assignments": "Throughout semester",
    "field_training": "Throughout semester",
    "other": "Throughout semester",
}

DEFAULT_COURSE_MATRIX_GROUPS = [
    (
        "Knowledge & Understanding",
        [
            ("a1", "A1"),
            ("a2", "A2"),
            ("a3", "A3"),
            ("a4", "A4"),
            ("a5", "A5"),
            ("a6", "A6"),
            ("a7", "A7"),
            ("a8", "A8"),
            ("a9", "A9"),
            ("a10", "A10"),
            ("a11", "A11"),
        ],
    ),
    (
        "Intellectual Skills",
        [
            ("b1", "B1"), ("b2", "B2"), ("b3", "B3"), ("b4", "B4"), ("b5", "B5"),
            ("b6", "B6"), ("b7", "B7"), ("b8", "B8"), ("b9", "B9"), ("b10", "B10"),
        ],
    ),
    (
        "Professional & Practical Skills",
        [
            ("c1", "C1"), ("c2", "C2"), ("c3", "C3"), ("c4", "C4"), ("c5", "C5"),
            ("c6", "C6"), ("c7", "C7"), ("c8", "C8"), ("c9", "C9"), ("c10", "C10"),
            ("c11", "C11"), ("c12", "C12"), ("c13", "C13"),
        ],
    ),
    (
        "General & Transferable Skills",
        [("d1", "D1"), ("d2", "D2"), ("d3", "D3"), ("d4", "D4"), ("d5", "D5")],
    ),
]

ASSESSMENT_COLUMN_LABELS = [
    ("mcq", "MCQ"),
    ("short_essay", "Short Essay Q"),
    ("long_essay", "Long Essay Q"),
    ("true_false", "True & False"),
    ("modified_true_false", "Modified True & False"),
    ("short_answer", "Short Answer Q"),
    ("match", "Match"),
    ("complete", "Complete"),
    ("problem_solving", "Problem Solving"),
    ("practical_clinical", "Practical / Clinical"),
    ("oral_exam", "Oral Exam"),
    ("assignment_project", "Assignment / Project / Research"),
    ("requirements", "Requirements"),
]

QUESTION_TYPE_LABELS = ASSESSMENT_COLUMN_LABELS[:9]

BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_LOGO_PATH = BASE_DIR / "backend" / "assets" / "galala_logo.jpeg"
CATALOGS_PATHS = [
    BASE_DIR / "frontend" / "public" / "catalogs.json",
    BASE_DIR / "frontend" / "dist" / "catalogs.json",
]

DocumentKey = Literal[
    "course-spec",
    "course-matrix",
    "teaching-matrix",
    "assessment-matrix",
    "course-report",
    "blueprint-written",
    "all",
]


class ValidationIssue(TypedDict):
    key: str
    message: str
    tab: str
    labelKey: str
    severity: str
    documentKeys: list[str]


ALL_DOCUMENTS: list[DocumentKey] = [
    "course-spec",
    "course-matrix",
    "teaching-matrix",
    "assessment-matrix",
    "course-report",
    "blueprint-written",
    "all",
]
SPEC_DOCUMENTS: list[DocumentKey] = ["course-spec", "all"]
SCHEDULE_DOCUMENTS: list[DocumentKey] = [
    "course-spec",
    "course-matrix",
    "teaching-matrix",
    "assessment-matrix",
    "all",
]
ASSESSMENT_TOPIC_DOCUMENTS: list[DocumentKey] = ["assessment-matrix", "blueprint-written", "all"]


@lru_cache(maxsize=1)
def load_catalogs() -> dict[str, object]:
    for path in CATALOGS_PATHS:
        if not path.exists():
            continue
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
    return {}


def course_matrix_groups_for_program(program_name: str) -> list[tuple[str, list[tuple[str | None, str]]]]:
    catalogs = load_catalogs()
    for program in catalogs.get("programs", []):
        if program.get("name") != program_name:
            continue
        groups: list[tuple[str, list[tuple[str | None, str]]]] = []
        for group in program.get("standards", []):
            codes = [(code.get("key"), code.get("label")) for code in group.get("codes", []) if code.get("key")]
            if codes:
                groups.append((group.get("label", ""), codes))
        if groups:
            return groups
    return DEFAULT_COURSE_MATRIX_GROUPS


def course_matrix_columns_for_program(program_name: str) -> list[tuple[str | None, str]]:
    return [column for _, columns in course_matrix_groups_for_program(program_name) for column in columns]


def make_issue(
    key: str,
    message: str,
    tab: str,
    label_key: str,
    document_keys: list[DocumentKey],
) -> ValidationIssue:
    return {
        "key": key,
        "message": message,
        "tab": tab,
        "labelKey": label_key,
        "severity": "blocking",
        "documentKeys": list(document_keys),
    }


def relevant_issues(
    issues: list[ValidationIssue], document_key: DocumentKey | None = None
) -> list[ValidationIssue]:
    if document_key is None:
        return issues
    return [issue for issue in issues if document_key in issue["documentKeys"]]


def parse_number(value: str) -> float:
    stripped = (value or "").strip()
    if not stripped:
        return 0.0
    try:
        number = float(stripped)
        return number if math.isfinite(number) else 0.0
    except ValueError:
        return 0.0


def format_number(value: float, decimals: int = 0) -> str:
    if decimals == 0 and float(value).is_integer():
        return str(int(value))
    formatted = f"{value:.{decimals}f}"
    return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted


def sanitize_filename(value: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", value.strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return cleaned or "Untitled"


def get_clo(data: FullCourseData, clo_index: Optional[int]):
    if clo_index is None or clo_index < 0 or clo_index >= len(data.clos):
        return None
    clo = data.clos[clo_index]
    if not (clo.clo_code or "").strip() or not (clo.clo_text or "").strip():
        return None
    return clo


def clo_code(data: FullCourseData, clo_index: Optional[int]) -> str:
    clo = get_clo(data, clo_index)
    return clo.clo_code if clo else ""


def clo_text(data: FullCourseData, clo_index: Optional[int]) -> str:
    clo = get_clo(data, clo_index)
    return clo.clo_text if clo else ""


def clo_label(data: FullCourseData, clo_index: Optional[int]) -> str:
    clo = get_clo(data, clo_index)
    return f"{clo.clo_code} - {clo.clo_text}" if clo else ""


def report_clo_text(data: FullCourseData, clo_indexes: list[int]) -> str:
    texts = [clo_text(data, clo_index) for clo_index in clo_indexes]
    return "; ".join(text for text in texts if text)


def has_course_matrix_links(data: FullCourseData) -> bool:
    return any(any(row.ilos.values()) or bool(row.clo_ids) for row in data.course_matrix)


def has_teaching_matrix_links(data: FullCourseData) -> bool:
    return any(
        get_clo(data, row.clo_index) and any(row.methods.values())
        for topic in data.teaching_matrix
        for row in topic.rows
    )


def has_assessment_topics(data: FullCourseData) -> bool:
    return any(topic.source_week or (topic.title or "").strip() for topic in data.assessment_topics)


def has_assessment_matrix_rows(data: FullCourseData) -> bool:
    return any(
        get_clo(data, row.clo_index) and any((value or "").strip() not in {"", "0", "false", "False"} for value in row.values.values())
        for topic in data.assessment_matrix
        for row in topic.rows
    )


def has_blueprint_rows(data: FullCourseData) -> bool:
    return any(
        get_clo(data, row.clo_index)
        and (
            (row.num_lectures or "").strip()
            or any((value or "").strip() for value in row.marks.values())
            or any((value or "").strip() not in {"", "0", "false", "False"} for value in row.question_types.values())
        )
        for topic in data.blueprint_written
        for row in topic.rows
    )


def selection_value(value: str | bool | None) -> str:
    if isinstance(value, bool):
        return "1" if value else ""
    normalized = str(value or "").strip().lower()
    if not normalized or normalized in {"0", "false", "no"}:
        return ""
    return "1"


def has_broken_teaching_selections(data: FullCourseData) -> bool:
    return any(
        row.clo_index is not None and not get_clo(data, row.clo_index)
        for topic in data.teaching_matrix
        for row in topic.rows
    )


def has_broken_assessment_selections(data: FullCourseData) -> bool:
    return any(
        row.clo_index is not None and not get_clo(data, row.clo_index)
        for topic in data.assessment_matrix
        for row in topic.rows
    )


def has_broken_blueprint_selections(data: FullCourseData) -> bool:
    return any(
        row.clo_index is not None and not get_clo(data, row.clo_index)
        for topic in data.blueprint_written
        for row in topic.rows
    )


def has_broken_report_selections(data: FullCourseData) -> bool:
    return any(
        any(not get_clo(data, clo_index) for clo_index in assessment.clo_indexes)
        for assessment in data.course_report.assessments
    )


def finalized_data(source: FullCourseData) -> FullCourseData:
    data = source.model_copy(deep=True)
    data.course_info.university = data.course_info.university or "Galala University"
    credit_total = (
        parse_number(data.course_info.credit_theoretical)
        + parse_number(data.course_info.credit_practical)
        + parse_number(data.course_info.credit_other)
    )
    data.course_info.credit_total = format_number(credit_total)

    for index, row in enumerate(data.schedule):
        row.week = index + 1
        data.course_matrix[index].week = index + 1
        data.course_matrix[index].topic = row.topic
        data.teaching_matrix[index].topic_index = index
        data.teaching_matrix[index].topic_title = row.topic

    for index, assessment in enumerate(data.assessments):
        defaults = list(ASSESSMENT_METHOD_LABELS.items())
        if index < len(defaults):
            key, label = defaults[index]
            assessment.key = assessment.key or key
            assessment.label = assessment.label or label
            assessment.timing = assessment.timing or DEFAULT_ASSESSMENT_TIMINGS.get(assessment.key, "")
        if assessment.max_marks.strip():
            assessment.marks = assessment.max_marks
        elif data.version == "1":
            assessment.marks = format_number(parse_number(assessment.percentage), 1) if assessment.percentage.strip() else ""

    for index, assessment in enumerate(data.course_report.assessments):
        defaults = list(REPORT_ASSESSMENT_LABELS.items())
        if index < len(defaults):
            key, label = defaults[index]
            assessment.key = assessment.key or key
            assessment.label = assessment.label or label
            assessment.clo_indexes = sorted(set(assessment.clo_indexes))

    assessments_by_key = {item.key: item for item in data.assessments}
    for item in data.course_report.assessments:
        source_key = {
            "projects": "assignments",
        }.get(item.key, item.key)
        source = assessments_by_key.get(source_key)
        if source is not None:
            item.date = source.timing
            item.marks = source.max_marks or source.marks

    data.teaching_method_headers = (data.teaching_method_headers + DEFAULT_TEACHING_METHOD_HEADERS)[:12]
    for index in range(len(DEFAULT_TEACHING_METHOD_HEADERS)):
        if not data.teaching_method_headers[index]:
            data.teaching_method_headers[index] = DEFAULT_TEACHING_METHOD_HEADERS[index]

    schedule_by_week = {row.week: row for row in data.schedule}
    for index, topic in enumerate(data.assessment_topics):
        topic.slot = index + 1
        if topic.source_week and topic.source_week in schedule_by_week and not topic.title:
            topic.title = schedule_by_week[topic.source_week].topic
        data.assessment_matrix[index].topic_slot = index + 1
        data.assessment_matrix[index].source_week = topic.source_week
        data.assessment_matrix[index].topic_title = topic.title
        for row in data.assessment_matrix[index].rows:
            row.values = {key: selection_value(value) for key, value in row.values.items()}
        data.blueprint_written[index].topic_slot = index + 1
        data.blueprint_written[index].source_week = topic.source_week
        data.blueprint_written[index].topic_title = topic.title
        for row in data.blueprint_written[index].rows:
            row.question_types = {key: selection_value(value) for key, value in row.question_types.items()}

    report = data.course_report
    if data.course_info.coordinator_name.strip() and not report.instructors[0].name.strip():
        report.instructors[0].name = data.course_info.coordinator_name
    report.students_failed = format_number(
        max(parse_number(report.students_completed) - parse_number(report.students_passed), 0.0)
    )
    completed = parse_number(report.students_completed)
    started = parse_number(report.students_started)
    pct_success = parse_number(report.students_passed) / completed * 100 if completed > 0 else 0.0
    report.pct_success = format_number(pct_success, 1) if completed > 0 else ""
    report.pct_failure = format_number(max(100.0 - pct_success, 0.0), 1) if completed > 0 else ""
    report.feedback_percentage = format_number(
        parse_number(report.feedback_count) / started * 100, 1
    ) if started > 0 and report.feedback_count.strip() else ""
    for key in GRADE_KEYS:
        count = parse_number(report.grade_counts.get(key, ""))
        report.grade_pcts[key] = format_number(count / completed * 100, 1) if completed > 0 and report.grade_counts.get(key, "").strip() else ""
    return data


def examination_not_applicable(data: FullCourseData) -> bool:
    report = data.course_report
    return report.delivery_status in {"not_delivered", "zero_enrollment"} and bool(report.not_applicable_reason.strip()) and not data.examinations and not any(
        str(row.num_lectures or "").strip() or any(str(v or "").strip() for v in row.marks.values()) or any(selection_value(v) for v in row.question_types.values())
        for topic in data.blueprint_written for row in topic.rows
    )


def validation_issues(data: FullCourseData) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    info = data.course_info
    required_pairs = [
        ("course_name", "Course Name", info.course_name),
        ("course_code", "Course Code", info.course_code),
        ("department", "Department", info.department),
        ("faculty", "Faculty", info.faculty),
        ("semester", "Semester", info.semester),
        ("academic_year", "Academic Year", info.academic_year),
        ("course_type", "Course Type", info.course_type),
        ("academic_level", "Academic Level", info.academic_level),
        ("coordinator_name", "Course Coordinator", info.coordinator_name),
    ]
    for field, label, value in required_pairs:
        if not (value or "").strip():
            issues.append(
                make_issue(
                    f"course-info.{field}",
                    f"{label} is required.",
                    "/course-info",
                    "courseInfo",
                    ALL_DOCUMENTS,
                )
            )

    if not any((clo.clo_code or "").strip() and (clo.clo_text or "").strip() for clo in data.clos):
        issues.append(
            make_issue(
                "clos.required",
                "At least one CLO must include both code and text.",
                "/clos",
                "clos",
                SPEC_DOCUMENTS,
            )
        )
    if not any((row.topic or "").strip() for row in data.schedule):
        issues.append(
            make_issue(
                "schedule.required",
                "At least one week topic must be filled in.",
                "/schedule",
                "schedule",
                SCHEDULE_DOCUMENTS,
            )
        )
    if parse_number(info.credit_total) <= 0:
        issues.append(
            make_issue(
                "course-info.credit_total",
                "Credit hours total must be greater than zero.",
                "/course-info",
                "courseInfo",
                ALL_DOCUMENTS,
            )
        )

    assessment_total = sum(parse_number(item.percentage) for item in data.assessments if not item.archived)
    legacy_policy = data.policy.get("profile", "legacy") == "legacy"
    midterm_total = sum(parse_number(item.percentage) for item in data.assessments if item.key == "midterm" and not item.archived)
    final_group_total = sum(
        parse_number(item.percentage)
        for item in data.assessments
        if item.key == "final_written" and not item.archived
    )
    remaining_group_total = sum(
        parse_number(item.percentage)
        for item in data.assessments
        if item.key not in {"midterm", "final_written"} and not item.archived
    )
    blueprint_midterm_total = sum(
        parse_number(row.marks.get("m", ""))
        for topic in data.blueprint_written
        for row in topic.rows
    )
    blueprint_final_total = sum(
        parse_number(row.marks.get("f", ""))
        for topic in data.blueprint_written
        for row in topic.rows
    )
    has_blueprint_mark_input = any(
        (row.marks.get("m", "") or "").strip() or (row.marks.get("f", "") or "").strip()
        for topic in data.blueprint_written
        for row in topic.rows
    )
    has_assessment_input = any((item.percentage or "").strip() for item in data.assessments)
    if has_assessment_input and abs(assessment_total - 100.0) > 0.01:
        issues.append(
            make_issue(
                "assessment.total",
                f"Assessment percentages must sum to 100 (current total: {format_number(assessment_total, 1)}).",
                "/assessment",
                "assessment",
                SPEC_DOCUMENTS,
            )
        )
    if legacy_policy and has_assessment_input and abs(midterm_total - 10.0) > 0.01:
        issues.append(
            make_issue(
                "assessment.midterm_total",
                f"Midterm exam must equal 10 (current total: {format_number(midterm_total, 1)}).",
                "/assessment",
                "assessment",
                ALL_DOCUMENTS,
            )
        )
    if legacy_policy and has_assessment_input and abs(final_group_total - 40.0) > 0.01:
        issues.append(
            make_issue(
                "assessment.final_group_total",
                f"Final Written Exam must equal 40 (current total: {format_number(final_group_total, 1)}).",
                "/assessment",
                "assessment",
                ALL_DOCUMENTS,
            )
        )
    if legacy_policy and has_assessment_input and abs(remaining_group_total - 50.0) > 0.01:
        issues.append(
            make_issue(
                "assessment.remaining_group_total",
                f"Remaining assessments must equal 50 (current total: {format_number(remaining_group_total, 1)}).",
                "/assessment",
                "assessment",
                ALL_DOCUMENTS,
            )
        )
    if not data.examinations and legacy_policy and abs(blueprint_midterm_total - 10.0) > 0.01:
        issues.append(
            make_issue(
                "blueprint.midterm_total",
                f"Blueprint M total must equal 10 (current total: {format_number(blueprint_midterm_total, 1)}).",
                "/blueprint",
                "blueprint",
                ["blueprint-written", "all"],
            )
        )
    if not data.examinations and legacy_policy and abs(blueprint_final_total - 40.0) > 0.01:
        issues.append(
            make_issue(
                "blueprint.final_total",
                f"Blueprint F total must equal 40 (current total: {format_number(blueprint_final_total, 1)}).",
                "/blueprint",
                "blueprint",
                ["blueprint-written", "all"],
            )
        )

    if not (data.resources.main_reference or "").strip():
        issues.append(
            make_issue(
                "resources.main_reference",
                "Main Reference is required for Course Specification.",
                "/resources",
                "resources",
                SPEC_DOCUMENTS,
            )
        )
    if not has_course_matrix_links(data):
        issues.append(
            make_issue(
                "course-matrix.required",
                "At least one course matrix mapping must be selected.",
                "/course-matrix",
                "courseMatrix",
                ["course-matrix", "all"],
            )
        )
    if has_broken_teaching_selections(data):
        issues.append(
            make_issue(
                "teaching-matrix.invalid_clo",
                "Teaching Matrix contains a CLO reference that no longer matches the Course Learning Outcomes page.",
                "/teaching-matrix",
                "teachingMatrix",
                ["teaching-matrix", "all"],
            )
        )
    if not has_teaching_matrix_links(data):
        issues.append(
            make_issue(
                "teaching-matrix.required",
                "At least one teaching matrix row must include a CLO and a teaching method.",
                "/teaching-matrix",
                "teachingMatrix",
                ["teaching-matrix", "all"],
            )
        )
    if not has_assessment_topics(data) and not data.examinations:
        issues.append(
            make_issue(
                "assessment-topics.required",
                "Select or name at least one assessed topic.",
                "/assessment-matrix",
                "assessmentMatrix",
                ASSESSMENT_TOPIC_DOCUMENTS,
            )
        )
    if has_broken_assessment_selections(data):
        issues.append(
            make_issue(
                "assessment-matrix.invalid_clo",
                "Assessment Matrix contains a CLO reference that no longer matches the Course Learning Outcomes page.",
                "/assessment-matrix",
                "assessmentMatrix",
                ["assessment-matrix", "all"],
            )
        )
    if not has_assessment_matrix_rows(data):
        issues.append(
            make_issue(
                "assessment-matrix.required",
                "At least one assessment matrix row must include a CLO and an assessment value.",
                "/assessment-matrix",
                "assessmentMatrix",
                ["assessment-matrix", "all"],
            )
        )
    if has_broken_blueprint_selections(data):
        issues.append(
            make_issue(
                "blueprint.invalid_clo",
                "Blueprint rows contain a CLO reference that no longer matches the Course Learning Outcomes page.",
                "/blueprint",
                "blueprint",
                ["blueprint-written", "all"],
            )
        )
    if not has_blueprint_rows(data) and not data.examinations:
        issues.append(
            make_issue(
                "blueprint.required",
                "At least one blueprint row must include a CLO and exam data.",
                "/blueprint",
                "blueprint",
                ["blueprint-written", "all"],
            )
        )
    if has_broken_report_selections(data):
        issues.append(
            make_issue(
                "course-report.invalid_clo",
                "Course Report assessment rows contain a CLO reference that no longer matches the Course Learning Outcomes page.",
                "/course-report",
                "courseReport",
                ["course-report", "all"],
            )
        )
    if parse_number(data.course_report.students_started) <= 0 and data.course_report.delivery_status == "delivered":
        issues.append(
            make_issue(
                "course-report.students_started",
                "Course report generation requires Students Started to be greater than zero.",
                "/course-report",
                "courseReport",
                ["course-report", "all"],
            )
        )
    from backend.generators.course_rules import additional_issues
    issues.extend(additional_issues(data))
    if examination_not_applicable(data):
        issues = [item for item in issues if not item["key"].startswith(("blueprint.", "blueprint_written."))]
    return issues


def validation_errors(data: FullCourseData, document_key: DocumentKey | None = None) -> list[str]:
    return [issue["message"] for issue in relevant_issues(validation_issues(data), document_key)]


def enforce_valid(data: FullCourseData, document_key: DocumentKey | None = None) -> FullCourseData:
    prepared = finalized_data(data)
    issues = relevant_issues(validation_issues(prepared), document_key=document_key)
    if issues:
        raise HTTPException(
            status_code=422,
            detail={"issues": issues, "errors": [issue["message"] for issue in issues]},
        )
    return prepared


async def load_logo_bytes(upload: UploadFile | None) -> bytes:
    if upload is not None:
        content = await upload.read()
        if content:
            return content
    if not DEFAULT_LOGO_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="Default logo not found. Run scripts/prepare_assets.py before starting the app.",
        )
    return DEFAULT_LOGO_PATH.read_bytes()


def make_zip_filename(data: FullCourseData) -> str:
    code = sanitize_filename(data.course_info.course_code or "COURSE")
    name = sanitize_filename(data.course_info.course_name or "Untitled")
    return f"{code} - {name} - All Documents.zip"


def doc_name(data: FullCourseData, suffix: str) -> str:
    code = sanitize_filename(data.course_info.course_code or "COURSE")
    name = sanitize_filename(data.course_info.course_name or "Untitled")
    return f"{code} - {name}{suffix}.docx"
