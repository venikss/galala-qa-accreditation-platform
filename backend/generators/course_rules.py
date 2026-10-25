"""Submission/export rules shared by the course lifecycle and document adapters.

Drafts may contain incomplete or invalid numeric text. Reject contradictions at
the relevant milestone instead of losing the draft or quietly coercing values.
"""
from __future__ import annotations

import math
import re

from backend.models.course_data import FullCourseData


def additional_issues(data: FullCourseData) -> list[dict]:
    from backend.generators.common import make_issue, get_clo, ALL_DOCUMENTS, SPEC_DOCUMENTS, SCHEDULE_DOCUMENTS

    issues: list[dict] = []
    report_docs = ["course-report", "all"]
    exam_docs = ["blueprint-written", "all"]

    def add(key, message, tab, label, docs):
        issues.append(make_issue(key, message, tab, label, docs))

    def number(value, key, tab, label, docs, *, maximum=None, integer=False, required=False):
        raw = str(value if value is not None else "").strip()
        if not raw and not required:
            return None
        try:
            result = float(raw)
            if not math.isfinite(result) or result < 0 or (maximum is not None and result > maximum) or (integer and not result.is_integer()):
                raise ValueError()
            return result
        except (TypeError, ValueError, OverflowError):
            limit = f"0–{maximum}" if maximum is not None else "nonnegative"
            add(key, f"Enter a finite {limit} {'whole number' if integer else 'number'}.", tab, label, docs)
            return None

    def unique(values, key, tab, label, docs):
        filled = [str(x).strip().casefold() for x in values if str(x).strip()]
        if len(set(filled)) != len(filled):
            add(key, "Identifiers must be unique within this course.", tab, label, docs)

    credit_limit = number(data.policy.get('credit_maximum', 4), 'policy.credit_maximum', '/course-info', 'courseInfo', ALL_DOCUMENTS, maximum=1000, required=True)
    hour_limit = number(data.policy.get('max_weekly_hours', 40), 'policy.max_weekly_hours', '/schedule', 'schedule', SCHEDULE_DOCUMENTS, maximum=168, required=True)
    for field in ("credit_theoretical", "credit_practical", "credit_other"):
        number(getattr(data.course_info, field), f"course_info.{field}", "/course-info", "courseInfo", ALL_DOCUMENTS, maximum=credit_limit if credit_limit is not None else 4, integer=not data.policy.get("fractional_credits", False))
    if len(data.course_info.course_code) > 40 or len(data.course_info.course_name) > 300:
        add("course-info.identity_length", "Course code must fit 40 characters and course name 300 characters.", "/course-info", "courseInfo", ALL_DOCUMENTS)

    unique([c.clo_code for c in data.clos], "clos.duplicate_codes", "/clos", "clos", SPEC_DOCUMENTS)
    unique([c.id for c in data.clos], "clos.duplicate_ids", "/clos", "clos", ALL_DOCUMENTS)
    unique([t.id for t in data.schedule], "schedule.duplicate_ids", "/schedule", "schedule", SCHEDULE_DOCUMENTS)
    valid_clos = {c.id for c in data.clos if c.clo_code.strip() and c.clo_text.strip()}
    for i, clo in enumerate(data.clos):
        if bool(clo.clo_code.strip()) != bool(clo.clo_text.strip()):
            add(f"clos.{i}.pair", "CLO code and description must be supplied together.", "/clos", "clos", SPEC_DOCUMENTS)
        unique([p.get("code", "") for p in clo.plo_links], f"clos.{i}.plo_links", "/clos", "clos", SPEC_DOCUMENTS)
        if any(not str(p.get("code", "")).strip() or not str(p.get("text", "")).strip() for p in clo.plo_links):
            add(f"clos.{i}.plo_pair", "Each linked PLO needs its official code and wording.", "/clos", "clos", SPEC_DOCUMENTS)

    for i, row in enumerate(data.schedule):
        values = {}
        for field in ("total_weekly_hours", "theoretical_hours", "training_hours", "self_learning_hours", "other_hours"):
            values[field] = number(getattr(row, field), f"schedule.{i}.{field}", "/schedule", "schedule", SCHEDULE_DOCUMENTS, maximum=hour_limit if hour_limit is not None else 40)
        components = [values[k] for k in values if k != "total_weekly_hours"]
        if values["total_weekly_hours"] is not None and any(v is not None for v in components) and abs(values["total_weekly_hours"] - sum(v or 0 for v in components)) > .01:
            add(f"schedule.{i}.breakdown", "Hours breakdown must match the total.", "/schedule", "schedule", SCHEDULE_DOCUMENTS)
        if any(c not in valid_clos for c in row.clo_ids):
            add(f"schedule.{i}.clo_ids", "Weekly Schedule refers to a missing CLO.", "/schedule", "schedule", SCHEDULE_DOCUMENTS)

    active = [a for a in data.assessments if not a.archived]
    unique([a.key for a in data.assessments], "assessment.duplicate_keys", "/assessment", "assessment", ALL_DOCUMENTS)
    unique([a.id for a in data.assessments], "assessment.duplicate_ids", "/assessment", "assessment", ALL_DOCUMENTS)
    for i, row in enumerate(active):
        weight = number(row.percentage, f"assessments.{i}.percentage", "/assessment", "assessment", SPEC_DOCUMENTS, maximum=100)
        maximum = number(row.max_marks or row.marks, f"assessments.{i}.max_marks", "/assessment", "assessment", SPEC_DOCUMENTS)
        if weight and (not row.label.strip() or (data.version != "1" and (maximum is None or maximum <= 0))):
            add(f"assessments.{i}.required", "An active weighted assessment needs a name and positive maximum marks.", "/assessment", "assessment", SPEC_DOCUMENTS)
        if weight and row.category == "other" and not row.other_description.strip():
            add(f"assessments.{i}.other_description", "Describe the Other assessment method.", "/assessment", "assessment", SPEC_DOCUMENTS)
        if any(c not in valid_clos for c in row.clo_ids):
            add(f"assessments.{i}.clo_ids", "Assessment refers to a missing CLO.", "/assessment", "assessment", SPEC_DOCUMENTS)
    if not any(a.percentage.strip() for a in active):
        add("assessment.total", "Assessment percentages must sum to exactly 100%.", "/assessment", "assessment", SPEC_DOCUMENTS)
    for group in data.policy.get("assessment_groups", []):
        category = group.get("category", "")
        target = number(group.get("percentage"), "policy.assessment_groups", "/assessment", "assessment", SPEC_DOCUMENTS, maximum=100, required=True)
        total = sum(float(a.percentage or 0) for a in active if a.category == category and _finite(a.percentage))
        if target is not None and abs(total - target) > .01:
            add(f"assessment.group.{category}", f"Assessment group {category} must total {target}%.", "/assessment", "assessment", SPEC_DOCUMENTS)

    for i, row in enumerate(data.course_matrix):
        if (any(row.ilos.values()) or row.clo_ids) and not row.topic.strip():
            add(f"course-matrix.{i}.topic", "A course matrix mapping needs a named topic.", "/course-matrix", "courseMatrix", ["course-matrix", "all"])
        if any(c not in valid_clos for c in row.clo_ids):
            add(f"course-matrix.{i}.clo_ids", "Course matrix refers to a missing CLO.", "/course-matrix", "courseMatrix", ["course-matrix", "all"])
    for field, tab, label, docs, selection in (
        ("teaching_matrix", "/teaching-matrix", "teachingMatrix", ["teaching-matrix", "all"], lambda r: any(r.methods.values())),
        ("assessment_matrix", "/assessment-matrix", "assessmentMatrix", ["assessment-matrix", "all"], lambda r: any(str(v).strip() not in ("", "0", "false", "False") for v in r.values.values())),
        ("blueprint_written", "/blueprint", "blueprint", exam_docs, lambda r: bool(r.num_lectures.strip()) or any(str(v).strip() for v in r.marks.values()) or any(str(v).strip() not in ("", "0", "false", "False") for v in r.question_types.values())),
    ):
        for i, topic in enumerate(getattr(data, field)):
            for j, row in enumerate(topic.rows):
                if row.clo_id and row.clo_id not in valid_clos:
                    add(f"{field}.{i}.{j}.clo_id", "A previously linked CLO is missing. Select its replacement explicitly.", tab, label, docs)
                if selection(row) and (not topic.topic_title.strip() or not get_clo(data, row.clo_index)):
                    add(f"{field}.{i}.{j}.reference", "A mapping needs a named topic and a valid CLO on the same row.", tab, label, docs)
                if field == "blueprint_written":
                    number(row.num_lectures, f"blueprint.{i}.{j}.lectures", tab, label, docs, integer=True)
                    for key, value in row.marks.items():
                        number(value, f"blueprint.{i}.{j}.{key}", tab, label, docs)

    unique([r.get("id", "") for r in data.timetable], "timetable.duplicate_ids", "/schedule", "schedule", ["all"])
    for i, row in enumerate(data.timetable):
        if any(str(row.get(k, "")).strip() for k in ("day", "start_time", "end_time", "room", "section", "instructor")):
            start, end = str(row.get("start_time", "")), str(row.get("end_time", ""))
            valid = lambda t: bool(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", t))
            if not str(row.get("day", "")).strip() or not valid(start) or not valid(end) or end <= start:
                add(f"timetable.{i}.times", "Semester Schedule needs a day and an end time later than its start time.", "/schedule", "schedule", ["all"])

    report = data.course_report
    for i, assessment in enumerate(report.assessments):
        if any(key not in valid_clos for key in (assessment.clo_ids or [])):
            add(f"course_report.assessments.{i}.clo_ids", "A previously linked report CLO is missing. Select its replacement explicitly.", "/course-report", "courseReport", report_docs)
    counts = {}
    for field in ("students_started", "students_completed", "students_passed", "students_absent", "feedback_count"):
        counts[field] = number(getattr(report, field), f"course_report.{field}", "/course-report", "courseReport", report_docs, integer=True)
    for lower, upper in (("students_completed", "students_started"), ("students_passed", "students_completed"), ("students_absent", "students_started"), ("feedback_count", "students_started")):
        if counts[lower] is not None and counts[lower] > (counts[upper] or 0):
            add(f"course_report.{lower}.population", f"{lower.replace('_', ' ')} cannot exceed {upper.replace('_', ' ')}.", "/course-report", "courseReport", report_docs)
    grades = [number(v, f"course_report.grade_counts.{k}", "/course-report", "courseReport", report_docs, integer=True) for k, v in report.grade_counts.items()]
    if any(g is not None for g in grades) and sum(g or 0 for g in grades) != (counts["students_passed"] or 0):
        add("course_report.grade_counts", "Passing grade counts must reconcile with students passed.", "/course-report", "courseReport", report_docs)
    if report.delivery_status not in {"delivered", "not_delivered", "zero_enrollment"}:
        add("course_report.delivery_status", "Choose a recognized course delivery status.", "/course-report", "courseReport", report_docs)
    elif report.delivery_status != "delivered":
        if not report.not_applicable_reason.strip():
            add("course_report.not_applicable_reason", "A not-delivered or zero-enrollment report needs an explanation.", "/course-report", "courseReport", report_docs)
        if any(v for v in counts.values()):
            add("course_report.delivery_counts", "A non-delivered or zero-enrollment report cannot claim student results.", "/course-report", "courseReport", report_docs)

    topics = {s.id for s in data.schedule if s.topic.strip()}
    for i, exam in enumerate(data.examinations):
        prefix = f"examinations.{i}"
        activity = next((a for a in active if a.key == exam.get("assessment_key") or a.id == exam.get("activity_id")), None)
        if activity is None:
            add(prefix + ".activity", "Examination needs an active assessment activity.", "/blueprint", "blueprint", exam_docs)
        if not exam.get("title") or not exam.get("policy_reference") or not exam.get("date"):
            add(prefix + ".identity", "Examination title and academic policy reference are required.", "/blueprint", "blueprint", exam_docs)
        duration = number(exam.get("duration_minutes"), prefix + ".duration", "/blueprint", "blueprint", exam_docs, integer=True, required=True)
        if duration == 0:
            add(prefix + ".duration_positive", "Examination duration must be positive.", "/blueprint", "blueprint", exam_docs)
        questions = exam.get("questions", exam.get("blueprint", {}).get("rows", []))
        if not questions:
            add(prefix + ".questions", "The examination blueprint needs question coverage.", "/blueprint", "blueprint", exam_docs)
        unique([q.get("identifier", q.get("question_id", "")) for q in questions], prefix + ".identifiers", "/blueprint", "blueprint", exam_docs)
        total = 0
        for j, q in enumerate(questions):
            key = prefix + f".questions.{j}"
            value = number(q.get("marks"), key + ".marks", "/blueprint", "blueprint", exam_docs, required=True)
            if value == 0:
                add(key + ".positive_marks", "Each question requires positive marks.", "/blueprint", "blueprint", exam_docs)
            total += value or 0
            if q.get("topic_id") not in topics or not q.get("clo_ids") or any(c not in valid_clos for c in q.get("clo_ids", [])):
                add(key + ".coverage", "Each question needs a named topic and valid CLOs.", "/blueprint", "blueprint", exam_docs)
            if not q.get("identifier", q.get("question_id")) or not q.get("format", q.get("question_format")) or not q.get("cognitive_level"):
                add(key + ".classification", "Question identifier, format and cognitive level are required.", "/blueprint", "blueprint", exam_docs)
            levels = data.policy.get("cognitive_levels", [])
            if levels and q.get("cognitive_level") not in levels:
                add(key + ".cognitive_level", "Cognitive level is outside the selected academic policy.", "/blueprint", "blueprint", exam_docs)
        if activity is not None and _finite(activity.max_marks or activity.marks) and abs(total - float(activity.max_marks or activity.marks or 0)) > .01:
            add(prefix + ".total", "Blueprint question marks must equal the assessment maximum marks.", "/blueprint", "blueprint", exam_docs)
    return issues


def _finite(value):
    try:
        return math.isfinite(float(value or 0))
    except (TypeError, ValueError):
        return False
