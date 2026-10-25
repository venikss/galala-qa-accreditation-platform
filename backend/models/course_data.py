from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CoursePayloadModel(BaseModel):
    """Preserve additive academic fields when reading a historical payload."""
    model_config = ConfigDict(extra="allow")

ALL_ILO_CODES = [
    "a1",
    "a2",
    "a3",
    "a4",
    "a5",
    "a6",
    "a7",
    "a8",
    "a9",
    "a10",
    "a11",
    "b1",
    "b2",
    "b3",
    "b4",
    "b5",
    "b6",
    "b7",
    "b8",
    "b9",
    "b10",
    "c1",
    "c2",
    "c3",
    "c4",
    "c5",
    "c6",
    "c7",
    "c8",
    "c9",
    "c10",
    "c11",
    "c12",
    "c13",
    "d1",
    "d2",
    "d3",
    "d4",
    "d5",
]

TEACHING_METHOD_KEYS = [f"m{i}" for i in range(1, 13)]
DEFAULT_TEACHING_METHOD_HEADERS = [
    "Traditional Lectures",
    "Blended",
    "e-learning",
    "Distance learning",
    "Practical training",
    "Clinical training",
    "",
    "",
    "",
    "",
    "",
    "",
]

ASSESSMENT_COLUMN_KEYS = [
    "mcq",
    "short_essay",
    "long_essay",
    "true_false",
    "modified_true_false",
    "short_answer",
    "match",
    "complete",
    "problem_solving",
    "practical_clinical",
    "oral_exam",
    "assignment_project",
    "requirements",
]

QUESTION_TYPE_KEYS = [
    "mcq",
    "short_essay",
    "long_essay",
    "true_false",
    "modified_true_false",
    "short_answer",
    "match",
    "complete",
    "problem_solving",
]

GRADE_KEYS = ["aplus", "a", "bplus", "b", "cplus", "c", "dplus", "d"]
ASSESSED_TOPIC_SLOTS = 15

REPORT_ASSESSMENT_SOURCE_KEYS = {
    "exam1": "exam1",
    "exam2": "exam2",
    "midterm": "midterm",
    "final_practical": "final_practical",
    "final_oral": "final_oral",
    "final_written": "final_written",
    "field_training": "field_training",
    "projects": "assignments",
    "other": "other",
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


def bool_map(keys: list[str]) -> dict[str, bool]:
    return {key: False for key in keys}


def str_map(keys: list[str]) -> dict[str, str]:
    return {key: "" for key in keys}


class CourseInfo(CoursePayloadModel):
    course_name: str = ""
    course_code: str = ""
    department: str = ""
    faculty: str = ""
    university: str = "Galala University"
    academic_program: str = ""
    semester: str = ""
    academic_year: str = ""
    course_type: str = ""
    academic_level: str = ""
    coordinator_name: str = ""
    approval_date: str = ""
    approval_attachment: str = ""
    credit_theoretical: str = ""
    credit_practical: str = ""
    credit_other: str = ""
    credit_total: str = ""
    course_overview: str = ""

    @field_validator("course_code")
    @classmethod
    def normalize_course_code(cls, value: str) -> str:
        return (value or "").strip().upper()



class CLO(CoursePayloadModel):
    id: str = ""
    plo_links: list[dict] = Field(default_factory=list)
    po_code: str = ""
    po_text: str = ""
    clo_code: str = ""
    clo_text: str = ""


class WeekTopic(CoursePayloadModel):
    id: str = ""
    clo_ids: list[str] = Field(default_factory=list)
    activities: str = ""
    week: int
    topic: str = ""
    total_weekly_hours: str = ""
    theoretical_hours: str = ""
    training_hours: str = ""
    self_learning_hours: str = ""
    other_hours: str = ""


class AssessmentMethod(CoursePayloadModel):
    id: str = ""
    category: str = ""
    other_description: str = ""
    max_marks: str = ""
    clo_ids: list[str] = Field(default_factory=list)
    archived: bool = False
    key: str = ""
    label: str = ""
    timing: str = ""
    marks: str = ""
    percentage: str = ""


class Resources(CoursePayloadModel):
    main_reference: str = ""
    other_references: str = ""
    electronic_sources: str = ""
    learning_platform: str = ""
    other_resources: str = ""
    devices: str = ""
    supplies: str = ""
    electronic_programs: str = ""
    skill_labs: str = ""
    virtual_labs: str = ""
    other_facilities: str = ""


class AssessmentTopic(CoursePayloadModel):
    slot: int
    source_week: Optional[int] = None
    title: str = ""
    custom_title: bool = False


class CourseMatrixRow(CoursePayloadModel):
    clo_ids: list[str] = Field(default_factory=list)
    week: int
    topic: str = ""
    ilos: dict[str, bool] = Field(default_factory=lambda: bool_map(ALL_ILO_CODES))


class TeachingMatrixRow(CoursePayloadModel):
    clo_id: Optional[str] = None
    clo_index: Optional[int] = None
    methods: dict[str, bool] = Field(default_factory=lambda: bool_map(TEACHING_METHOD_KEYS))


class TeachingMatrixTopic(CoursePayloadModel):
    topic_index: int
    topic_title: str = ""
    rows: list[TeachingMatrixRow] = Field(default_factory=lambda: [TeachingMatrixRow() for _ in range(4)])


class AssessmentMatrixRow(CoursePayloadModel):
    clo_id: Optional[str] = None
    clo_index: Optional[int] = None
    values: dict[str, str] = Field(default_factory=lambda: str_map(ASSESSMENT_COLUMN_KEYS))


class AssessmentMatrixTopic(CoursePayloadModel):
    topic_slot: int
    topic_title: str = ""
    source_week: Optional[int] = None
    rows: list[AssessmentMatrixRow] = Field(default_factory=lambda: [AssessmentMatrixRow() for _ in range(4)])


class BlueprintRow(CoursePayloadModel):
    clo_id: Optional[str] = None
    clo_index: Optional[int] = None
    num_lectures: str = ""
    marks: dict[str, str] = Field(default_factory=lambda: str_map(["m", "q", "f"]))
    question_types: dict[str, str] = Field(default_factory=lambda: str_map(QUESTION_TYPE_KEYS))


class BlueprintTopic(CoursePayloadModel):
    topic_slot: int
    topic_title: str = ""
    source_week: Optional[int] = None
    rows: list[BlueprintRow] = Field(default_factory=lambda: [BlueprintRow() for _ in range(4)])


class InstructorInfo(CoursePayloadModel):
    name: str = ""
    specialty: str = ""
    degree: str = ""
    department: str = ""


class TeachingHours(CoursePayloadModel):
    theoretical: str = ""
    training: str = ""
    field: str = ""
    self_learning: str = ""
    other: str = ""
    weeks: str = ""


class ReportAssessment(CoursePayloadModel):
    clo_ids: Optional[list[str]] = None
    key: str = ""
    label: str = ""
    date: str = ""
    marks: str = ""
    questions: str = ""
    clo_indexes: list[int] = Field(default_factory=list)


class DevPlanRow(CoursePayloadModel):
    points: str = ""
    actions: str = ""
    methods: str = ""
    notes: str = ""


class CourseReport(CoursePayloadModel):
    delivery_status: str = "delivered"
    not_applicable_reason: str = ""
    ta_part_time: str = ""
    ta_full_time: str = ""
    staff_part_time: str = ""
    staff_full_time: str = ""
    instructors: list[InstructorInfo] = Field(default_factory=lambda: [InstructorInfo() for _ in range(4)])
    teaching_hours: TeachingHours = Field(default_factory=TeachingHours)
    teaching_notes: str = ""
    teaching_hours_notes: str = ""
    assessments: list[ReportAssessment] = Field(default_factory=list)
    assessment_comment: str = ""
    students_started: str = ""
    students_completed: str = ""
    students_absent: str = ""
    students_passed: str = ""
    pct_success: str = ""
    students_failed: str = ""
    pct_failure: str = ""
    grade_counts: dict[str, str] = Field(default_factory=lambda: str_map(GRADE_KEYS))
    grade_pcts: dict[str, str] = Field(default_factory=lambda: str_map(GRADE_KEYS))
    student_results_comment: str = ""
    feedback_means: str = ""
    feedback_timing: str = ""
    feedback_count: str = ""
    feedback_percentage: str = ""
    satisfaction_points: str = ""
    dissatisfaction_points: str = ""
    instructors_reflection: str = ""
    course_enhancement: str = ""
    dev_plan: list[DevPlanRow] = Field(default_factory=lambda: [DevPlanRow() for _ in range(4)])


def default_clos() -> list[CLO]:
    return [CLO() for _ in range(13)]


def default_schedule() -> list[WeekTopic]:
    return [WeekTopic(week=index + 1) for index in range(15)]


def default_assessments() -> list[AssessmentMethod]:
    return [
        AssessmentMethod(key="exam1", label="Exam 1 written (Semester work)", timing=DEFAULT_ASSESSMENT_TIMINGS["exam1"]),
        AssessmentMethod(key="exam2", label="Exam 2 (Semester work)", timing=DEFAULT_ASSESSMENT_TIMINGS["exam2"]),
        AssessmentMethod(
            key="midterm",
            label="Midterm exam",
            timing=DEFAULT_ASSESSMENT_TIMINGS["midterm"],
            marks="10",
            percentage="10",
        ),
        AssessmentMethod(
            key="final_written",
            label="Final Written Exam",
            timing=DEFAULT_ASSESSMENT_TIMINGS["final_written"],
            marks="40",
            percentage="40",
        ),
        AssessmentMethod(
            key="final_practical",
            label="Final Practical/Clinical Exam",
            timing=DEFAULT_ASSESSMENT_TIMINGS["final_practical"],
        ),
        AssessmentMethod(key="final_oral", label="Final Oral Exam", timing=DEFAULT_ASSESSMENT_TIMINGS["final_oral"]),
        AssessmentMethod(
            key="assignments",
            label="Assignments / Project / Portfolio / Logbook",
            timing=DEFAULT_ASSESSMENT_TIMINGS["assignments"],
        ),
        AssessmentMethod(
            key="field_training",
            label="Field training",
            timing=DEFAULT_ASSESSMENT_TIMINGS["field_training"],
        ),
        AssessmentMethod(key="other", label="Other (Mention)", timing=DEFAULT_ASSESSMENT_TIMINGS["other"]),
    ]


def default_course_matrix() -> list[CourseMatrixRow]:
    return [CourseMatrixRow(week=index + 1) for index in range(15)]


def default_teaching_matrix() -> list[TeachingMatrixTopic]:
    return [TeachingMatrixTopic(topic_index=index) for index in range(15)]


def default_assessment_topics() -> list[AssessmentTopic]:
    return [AssessmentTopic(slot=index + 1) for index in range(ASSESSED_TOPIC_SLOTS)]


def default_assessment_matrix() -> list[AssessmentMatrixTopic]:
    return [AssessmentMatrixTopic(topic_slot=index + 1) for index in range(ASSESSED_TOPIC_SLOTS)]


def default_blueprint() -> list[BlueprintTopic]:
    return [BlueprintTopic(topic_slot=index + 1) for index in range(ASSESSED_TOPIC_SLOTS)]


def default_report_assessments() -> list[ReportAssessment]:
    return [
        ReportAssessment(key="exam1", label="Exam (1) Semester work"),
        ReportAssessment(key="exam2", label="Exam (2) Semester work"),
        ReportAssessment(key="midterm", label="Midterm exam"),
        ReportAssessment(key="final_practical", label="Final Practical Exam"),
        ReportAssessment(key="final_oral", label="Final Oral Exam"),
        ReportAssessment(key="final_written", label="Final written exam"),
        ReportAssessment(key="field_training", label="Field training"),
        ReportAssessment(key="projects", label="Projects / Assignments / Portfolio / Logbook"),
        ReportAssessment(key="other", label="Other"),
    ]


class FullCourseData(CoursePayloadModel):
    version: str = "1"
    policy: dict = Field(default_factory=lambda: {"profile": "legacy"})
    sources: dict = Field(default_factory=dict)
    timetable: list[dict] = Field(default_factory=list, max_length=1000)
    examinations: list[dict] = Field(default_factory=list, max_length=100)
    course_info: CourseInfo = Field(default_factory=CourseInfo)
    clos: list[CLO] = Field(default_factory=default_clos, max_length=200)
    schedule: list[WeekTopic] = Field(default_factory=default_schedule, max_length=52)
    assessments: list[AssessmentMethod] = Field(default_factory=default_assessments, max_length=200)
    resources: Resources = Field(default_factory=Resources)
    teaching_method_headers: list[str] = Field(default_factory=lambda: DEFAULT_TEACHING_METHOD_HEADERS.copy())
    assessment_topics: list[AssessmentTopic] = Field(default_factory=default_assessment_topics)
    course_matrix: list[CourseMatrixRow] = Field(default_factory=default_course_matrix)
    teaching_matrix: list[TeachingMatrixTopic] = Field(default_factory=default_teaching_matrix)
    assessment_matrix: list[AssessmentMatrixTopic] = Field(default_factory=default_assessment_matrix)
    blueprint_written: list[BlueprintTopic] = Field(default_factory=default_blueprint)
    course_report: CourseReport = Field(default_factory=CourseReport)

    @field_validator('policy')
    @classmethod
    def validate_policy_shape(cls, value):
        if value.get('profile', 'legacy') not in ('legacy', 'flexible'):
            raise ValueError('Choose a recognized academic policy profile.')
        if 'fractional_credits' in value and not isinstance(value['fractional_credits'], bool):
            raise ValueError('Fractional-credit policy must be a boolean.')
        if not isinstance(value.get('assessment_groups', []), list) or any(not isinstance(g, dict) for g in value.get('assessment_groups', [])):
            raise ValueError('Assessment group policy must contain structured groups.')
        if not isinstance(value.get('cognitive_levels', []), list) or any(not isinstance(v, str) for v in value.get('cognitive_levels', [])):
            raise ValueError('Cognitive policy must contain named levels.')
        return value

    @field_validator('examinations')
    @classmethod
    def validate_examination_shapes(cls, values):
        for exam in values:
            questions = exam.get('questions', [])
            if not isinstance(questions, list) or len(questions) > 1000 or any(not isinstance(q, dict) for q in questions):
                raise ValueError('Examination questions must be structured rows.')
            for question in questions:
                if not isinstance(question.get('clo_ids', []), list) or any(not isinstance(v, str) for v in question.get('clo_ids', [])):
                    raise ValueError('Question CLO references must be a list of stable IDs.')
        return values

    @model_validator(mode="after")
    def normalize_lengths(self) -> "FullCourseData":
        # Historical templates have minimum slots. Never truncate supplied data.
        legacy = self.version == "1"
        def pad(rows, defaults, count):
            while len(rows) < count:
                rows.append(defaults[len(rows)])
            return rows
        if legacy:
            pad(self.clos, default_clos(), 13)
            pad(self.schedule, default_schedule(), 15)
            present = {r.key for r in self.assessments}
            self.assessments.extend(r for r in default_assessments() if r.key not in present)
        weeks = len(self.schedule)
        while len(self.course_matrix) < weeks:
            self.course_matrix.append(CourseMatrixRow(week=len(self.course_matrix)+1))
        while len(self.teaching_matrix) < weeks:
            self.teaching_matrix.append(TeachingMatrixTopic(topic_index=len(self.teaching_matrix)))
        if legacy:
            for topic in self.teaching_matrix:
                while len(topic.rows) < 4:
                    topic.rows.append(TeachingMatrixRow())
            for topic in self.assessment_matrix:
                while len(topic.rows) < 4:
                    topic.rows.append(AssessmentMatrixRow())
            for topic in self.blueprint_written:
                while len(topic.rows) < 4:
                    topic.rows.append(BlueprintRow())
            while len(self.course_report.instructors) < 4:
                self.course_report.instructors.append(InstructorInfo())
            while len(self.course_report.dev_plan) < 4:
                self.course_report.dev_plan.append(DevPlanRow())
        slots = max(len(self.assessment_topics), len(self.assessment_matrix), len(self.blueprint_written))
        while len(self.assessment_topics) < slots:
            self.assessment_topics.append(AssessmentTopic(slot=len(self.assessment_topics)+1))
        while len(self.assessment_matrix) < slots:
            self.assessment_matrix.append(AssessmentMatrixTopic(topic_slot=len(self.assessment_matrix)+1))
        while len(self.blueprint_written) < slots:
            self.blueprint_written.append(BlueprintTopic(topic_slot=len(self.blueprint_written)+1))
        while len(self.teaching_method_headers) < len(DEFAULT_TEACHING_METHOD_HEADERS):
            self.teaching_method_headers.append(DEFAULT_TEACHING_METHOD_HEADERS[len(self.teaching_method_headers)])
        if not self.course_report.instructors:
            self.course_report.instructors.append(InstructorInfo())
        for i, row in enumerate(self.clos):
            row.id = row.id or f"clo-{i+1}"
        for i, row in enumerate(self.schedule):
            row.id = row.id or f"topic-{i+1}"
        clo_indices = {row.id: i for i, row in enumerate(self.clos)}
        for group in (self.teaching_matrix, self.assessment_matrix, self.blueprint_written):
            for topic in group:
                for row in topic.rows:
                    if row.clo_id is None and row.clo_index is not None and 0 <= row.clo_index < len(self.clos):
                        row.clo_id = self.clos[row.clo_index].id
                    if row.clo_id:
                        # A missing stable ID is an unresolved reference, never
                        # permission to point at another outcome in that slot.
                        row.clo_index = clo_indices.get(row.clo_id)
        for i, row in enumerate(self.assessments):
            row.id = row.id or row.key or f"assessment-{i+1}"
            if not legacy and "max_marks" in row.model_fields_set:
                row.marks = row.max_marks
            row.category = row.category or (row.key if row.key in {"midterm", "final_written", "other"} else "coursework")
        if legacy:
            present = {r.key for r in self.course_report.assessments}
            self.course_report.assessments.extend(r for r in default_report_assessments() if r.key not in present)
        assessments_by_key = {item.key: item for item in self.assessments}
        for item in self.course_report.assessments:
            if item.clo_ids is None:
                item.clo_ids = [self.clos[i].id for i in item.clo_indexes if 0 <= i < len(self.clos)]
            else:
                item.clo_indexes = [clo_indices[key] for key in item.clo_ids if key in clo_indices]
            source_key = REPORT_ASSESSMENT_SOURCE_KEYS.get(item.key, item.key)
            source = assessments_by_key.get(source_key)
            if source is not None:
                item.date = source.timing
                item.marks = source.max_marks or source.marks
        return self
