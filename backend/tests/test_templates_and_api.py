from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from fastapi.testclient import TestClient
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from PIL import Image

from backend.generators.common import course_matrix_columns_for_program
from backend.generators.course_report import ASSESSMENT_COMMENT_LABEL, STUDENT_RESULTS_COMMENT_LABEL
from backend.generators.template_normalizer import normalize_all
from backend.main import app
from scripts.build_catalogs import build_catalogs

BASE_DIR = Path(__file__).resolve().parents[2]


def ensure_assets():
    normalize_all(BASE_DIR)
    (BASE_DIR / "frontend" / "public" / "catalogs.json").write_text(
        json.dumps(build_catalogs(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    destination = BASE_DIR / "backend" / "assets" / "galala_logo.jpeg"
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        Image.open(BASE_DIR / "GREEN.png").convert("RGB").save(destination, "JPEG", quality=90)


def sample_payload() -> dict:
    return {
        "version": "1",
        "course_info": {
            "course_name": "Algorithms",
            "course_code": "CS-301",
            "department": "Computer Science",
            "faculty": "Engineering",
            "university": "Galala University",
            "academic_program": "Computer Science",
            "semester": "Fall",
            "academic_year": "2026/2027",
            "course_type": "Compulsory",
            "academic_level": "Level 3",
            "coordinator_name": "Dr. Rana",
            "approval_date": "2026-09-01",
            "approval_attachment": "Department Council Minutes",
            "credit_theoretical": "2",
            "credit_practical": "1",
            "credit_other": "0",
            "credit_total": "",
            "course_overview": "Algorithms design and analysis.",
        },
        "clos": [
            {
                "po_code": "PO1",
                "po_text": "Apply fundamentals.",
                "clo_code": "CLO1",
                "clo_text": "Explain asymptotic analysis.",
            }
        ],
        "schedule": [
            {
                "week": 1,
                "topic": "Algorithm analysis",
                "total_weekly_hours": "3",
                "theoretical_hours": "2",
                "training_hours": "1",
                "self_learning_hours": "0",
                "other_hours": "0",
            }
        ],
        "assessments": [
            {"key": "exam1", "label": "Exam 1 written (Semester work)", "timing": "Week 5", "marks": "10", "percentage": "10"},
            {"key": "exam2", "label": "Exam 2 (Semester work)", "timing": "Week 8", "marks": "10", "percentage": "0"},
            {"key": "midterm", "label": "Midterm exam", "timing": "Week 10", "marks": "10", "percentage": "10"},
            {"key": "final_written", "label": "Final Written Exam", "timing": "Final exam period", "marks": "40", "percentage": "40"},
            {"key": "final_practical", "label": "Final Practical/Clinical Exam", "timing": "", "marks": "", "percentage": "0"},
            {"key": "final_oral", "label": "Final Oral Exam", "timing": "", "marks": "", "percentage": "0"},
            {"key": "assignments", "label": "Assignments / Project / Portfolio / Logbook", "timing": "Throughout semester", "marks": "40", "percentage": "40"},
            {"key": "field_training", "label": "Field training", "timing": "", "marks": "", "percentage": "0"},
            {"key": "other", "label": "Other (Mention)", "timing": "", "marks": "", "percentage": "0"},
        ],
        "resources": {
            "main_reference": "CLRS",
            "other_references": "",
            "electronic_sources": "",
            "learning_platform": "Canvas",
            "other_resources": "",
            "devices": "Computer lab",
            "supplies": "",
            "electronic_programs": "Python",
            "skill_labs": "",
            "virtual_labs": "",
            "other_facilities": "",
        },
        "teaching_method_headers": [
            "Traditional Lectures",
            "Blended",
            "e-learning",
            "Distance learning",
            "Practical training",
            "Clinical training",
            "Workshops",
            "Seminars",
            "Peer instruction",
            "Studio critiques",
            "Lab demonstrations",
            "Field observation",
        ],
        "assessment_topics": [
            {"slot": 1, "source_week": 1, "title": "Algorithm analysis"},
            {"slot": 2, "source_week": None, "title": ""},
            {"slot": 3, "source_week": None, "title": ""},
            {"slot": 4, "source_week": None, "title": ""},
            {"slot": 5, "source_week": None, "title": ""},
            {"slot": 6, "source_week": None, "title": ""},
        ],
        "course_matrix": [{"week": 1, "topic": "Algorithm analysis", "ilos": {"a1": True}}],
        "teaching_matrix": [
            {
                "topic_index": 0,
                "topic_title": "Algorithm analysis",
                "rows": [
                    {"clo_index": 0, "methods": {"m1": True}},
                    {"clo_index": None, "methods": {}},
                    {"clo_index": None, "methods": {}},
                    {"clo_index": None, "methods": {}},
                ],
            }
        ],
        "assessment_matrix": [
            {
                "topic_slot": 1,
                "topic_title": "Algorithm analysis",
                "source_week": 1,
                "rows": [
                    {"clo_index": 0, "values": {"mcq": "2"}}
                ],
            }
        ],
        "blueprint_written": [
            {
                "topic_slot": 1,
                "topic_title": "Algorithm analysis",
                "source_week": 1,
                "rows": [
                    {
                        "clo_index": 0,
                        "num_lectures": "2",
                        "marks": {"m": "10", "q": "1", "f": "40"},
                        "question_types": {"mcq": "2", "short_essay": "1"},
                    }
                ],
            }
        ],
        "course_report": {
            "ta_part_time": "1",
            "ta_full_time": "1",
            "staff_part_time": "0",
            "staff_full_time": "2",
            "instructors": [{"name": "Dr. Rana", "specialty": "Algorithms", "degree": "Professor", "department": "CS"}],
            "teaching_hours": {
                "theoretical": "30",
                "training": "15",
                "field": "0",
                "self_learning": "10",
                "other": "0",
                "weeks": "15",
            },
            "teaching_notes": "",
            "teaching_hours_notes": "",
            "assessments": [
                {
                    "key": "exam1",
                    "label": "Exam (1) Semester work",
                    "date": "Week 5",
                    "marks": "10",
                    "questions": "4",
                    "clo_indexes": [0],
                }
            ],
            "assessment_comment": "Assessment committee approved.",
            "students_started": "20",
            "students_completed": "20",
            "students_absent": "0",
            "students_passed": "18",
            "pct_success": "",
            "students_failed": "",
            "pct_failure": "",
            "grade_counts": {"aplus": "2", "a": "4", "bplus": "4", "b": "4", "cplus": "2", "c": "0", "dplus": "1", "d": "1"},
            "grade_pcts": {},
            "student_results_comment": "Strong performance overall.",
            "feedback_means": "Questionnaire",
            "feedback_timing": "End of semester",
            "feedback_count": "15",
            "feedback_percentage": "",
            "satisfaction_points": "Clear explanations.",
            "dissatisfaction_points": "Need more lab time.",
            "instructors_reflection": "More worked examples are needed.",
            "course_enhancement": "Add extra practice sheets.",
            "dev_plan": [{"points": "Labs", "actions": "Increase exercises", "methods": "Weekly lab sheet", "notes": "Phase in next term"}],
        },
    }


def read_document_xml(path: Path) -> str:
    with zipfile.ZipFile(path, "r") as archive:
        return archive.read("word/document.xml").decode("utf-8")


def assert_all_xml_parts_parse(content: bytes) -> None:
    with zipfile.ZipFile(io.BytesIO(content), "r") as archive:
        for name in archive.namelist():
            if name.endswith(".xml") or name.endswith(".rels"):
                ET.fromstring(archive.read(name))


def xml_parts(content: bytes) -> dict[str, str]:
    with zipfile.ZipFile(io.BytesIO(content), "r") as archive:
        return {
            name: archive.read(name).decode("utf-8")
            for name in archive.namelist()
            if name.endswith(".xml") or name.endswith(".rels")
        }


def test_normalized_templates_have_expected_placeholders():
    ensure_assets()
    course_spec_xml = read_document_xml(BASE_DIR / "backend" / "templates" / "CourseSpec_Template.docx")
    course_report_xml = read_document_xml(BASE_DIR / "backend" / "templates" / "CourseReport_Template.docx")

    assert "{{course_type}}" in course_spec_xml
    assert "{{academic_level}}" in course_spec_xml
    assert "{{approval_attachment}}" in course_spec_xml
    assert "{{grade_aplus_count}}" in course_report_xml
    assert "{{grade_aplus_pct}}" in course_report_xml
    assert "{{assessment_comment}}" in course_report_xml


def test_generate_all_returns_full_thirteen_folder_package_with_six_generated_docs():
    ensure_assets()
    client = TestClient(app)
    response = client.post("/api/generate/all", data={"payload": json.dumps(sample_payload())})

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    names = archive.namelist()
    folders = [name for name in names if name.endswith("/")]
    files = [name for name in names if not name.endswith("/")]
    assert len(folders) == 13
    assert len(files) == 6
    assert "1-Course specification/" in folders
    assert "2-Course report/" in folders
    assert "6-Matrices/" in folders
    assert "8-Blueprint for written exams/" in folders
    assert any(name.startswith("6-Matrices/") and name.endswith(" - Matrix.docx") for name in files)
    assert any(name.startswith("6-Matrices/") and name.endswith(" - Teaching Matrix.docx") for name in files)
    assert any(name.startswith("6-Matrices/") and name.endswith(" - Assessment Matrix.docx") for name in files)
    assert any(name.startswith("2-Course report/") and name.endswith("CourseReport.docx") for name in files)


def test_generate_all_places_uploaded_supporting_files_into_their_numbered_folders():
    ensure_assets()
    client = TestClient(app)
    response = client.post(
        "/api/generate/all",
        data={"payload": json.dumps(sample_payload())},
        files=[
            ("supporting_curriculum_vitae", ("cv.pdf", b"cv", "application/pdf")),
            (
                "supporting_past_exams",
                (
                    "exam.docx",
                    b"exam",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            ),
        ],
    )

    assert response.status_code == 200
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    names = archive.namelist()

    assert "3-Curriculum vitae (CV)/cv.pdf" in names
    assert "12-Course exams (past 3 years)/exam.docx" in names


def test_generate_validation_blocks_bad_assessment_total():
    ensure_assets()
    payload = sample_payload()
    payload["assessments"][6]["percentage"] = "45"
    client = TestClient(app)
    response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})

    assert response.status_code == 422
    body = response.json()
    assert "Assessment percentages must sum to 100" in json.dumps(body)
    assert body["detail"]["issues"][0]["tab"] == "/assessment"
    assert body["detail"]["issues"][0]["labelKey"] == "assessment"


def test_generate_validation_blocks_midterm_and_remaining_split():
    ensure_assets()
    payload = sample_payload()
    payload["assessments"][2]["percentage"] = "8"
    payload["assessments"][6]["percentage"] = "52"
    client = TestClient(app)
    response = client.post("/api/generate/course-matrix", data={"payload": json.dumps(payload)})

    assert response.status_code == 422
    body = response.json()
    assert any(issue["key"] == "assessment.midterm_total" for issue in body["detail"]["issues"])
    assert any(issue["key"] == "assessment.remaining_group_total" for issue in body["detail"]["issues"])
    assert any(issue["tab"] == "/assessment" for issue in body["detail"]["issues"])


def test_generate_validation_blocks_final_and_remaining_split():
    ensure_assets()
    payload = sample_payload()
    payload["assessments"][3]["percentage"] = "35"
    payload["assessments"][4]["percentage"] = "5"
    payload["assessments"][6]["percentage"] = "40"
    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert response.status_code == 422
    body = response.json()
    assert any(issue["key"] == "assessment.final_group_total" for issue in body["detail"]["issues"])
    assert any(issue["key"] == "assessment.remaining_group_total" for issue in body["detail"]["issues"])
    assert any(issue["tab"] == "/assessment" for issue in body["detail"]["issues"])


def test_generate_all_returns_tab_aware_validation_for_report_requirements():
    ensure_assets()
    payload = sample_payload()
    payload["course_report"]["students_started"] = "0"
    client = TestClient(app)
    response = client.post("/api/generate/all", data={"payload": json.dumps(payload)})

    assert response.status_code == 422
    body = response.json()
    assert any(issue["tab"] == "/course-report" for issue in body["detail"]["issues"])
    assert any(issue["key"] == "course-report.students_started" for issue in body["detail"]["issues"])


def test_template_documents_escape_xml_sensitive_values_and_render_midterm():
    ensure_assets()
    payload = sample_payload()
    payload["course_info"]["faculty"] = "Science & Engineering"
    payload["course_info"]["academic_program"] = "AI < Robotics > Systems"
    payload["course_report"]["assessment_comment"] = "A & B"

    client = TestClient(app)
    spec_response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})
    report_response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert spec_response.status_code == 200
    assert report_response.status_code == 200
    assert_all_xml_parts_parse(spec_response.content)
    assert_all_xml_parts_parse(report_response.content)

    spec_xml = xml_parts(spec_response.content)
    report_xml = xml_parts(report_response.content)
    spec_document = Document(io.BytesIO(spec_response.content))
    report_document = Document(io.BytesIO(report_response.content))

    assert "w:titlePg" not in spec_xml["word/document.xml"]
    assert "w:titlePg" not in report_xml["word/document.xml"]
    assert [paragraph.text.strip() for paragraph in spec_document.paragraphs if paragraph.text.strip()][:3] == [
        "Course Specification",
        "Academic Year: 2026/2027",
        "Basic Information",
    ]
    assert [paragraph.text.strip() for paragraph in report_document.paragraphs if paragraph.text.strip()][:3] == [
        "Course Report",
        "Academic Year: 2026/2027 | Semester: Fall",
        "Basic Information",
    ]
    spec_assessment_labels = [row.cells[1].text for row in spec_document.tables[3].rows[1:]]
    assert "Midterm exam" in spec_assessment_labels
    report_document_xml = report_xml["word/document.xml"]
    assert "{{ra_other_date}}" not in report_document_xml
    assert "{{ra_other_marks}}" not in report_document_xml
    assert "{{ra_other_questions}}" not in report_document_xml
    assert "{{ra_other_clos}}" not in report_document_xml


def test_spec_teaching_methods_and_landscape_subtitles_render_from_shared_state():
    ensure_assets()
    payload = sample_payload()

    client = TestClient(app)
    spec_response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})
    teaching_response = client.post("/api/generate/teaching-matrix", data={"payload": json.dumps(payload)})
    assessment_response = client.post("/api/generate/assessment-matrix", data={"payload": json.dumps(payload)})
    blueprint_response = client.post("/api/generate/blueprint-written", data={"payload": json.dumps(payload)})

    assert spec_response.status_code == 200
    assert teaching_response.status_code == 200
    assert assessment_response.status_code == 200
    assert blueprint_response.status_code == 200

    spec_document = Document(io.BytesIO(spec_response.content))
    spec_paragraphs = [paragraph.text.strip() for paragraph in spec_document.paragraphs if paragraph.text.strip()]
    assert "Traditional Lectures" in spec_paragraphs
    assert not any(set(text) == {"."} for text in spec_paragraphs)

    teaching_document = Document(io.BytesIO(teaching_response.content))
    assessment_document = Document(io.BytesIO(assessment_response.content))
    blueprint_document = Document(io.BytesIO(blueprint_response.content))

    expected_subtitle = "Algorithms | CS-301 | Fall 2026/2027"
    assert [paragraph.text.strip() for paragraph in teaching_document.paragraphs if paragraph.text.strip()][:2] == [
        "Teaching & Learning Matrix",
        expected_subtitle,
    ]
    assert [paragraph.text.strip() for paragraph in assessment_document.paragraphs if paragraph.text.strip()][:2] == [
        "Assessment Matrix",
        expected_subtitle,
    ]
    assert [paragraph.text.strip() for paragraph in blueprint_document.paragraphs if paragraph.text.strip()][:2] == [
        "Blueprint for Written Exams",
        expected_subtitle,
    ]


def test_course_spec_clo_table_uses_row_specific_po_values_from_payload():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))

    client = TestClient(app)
    response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    clo_table = document.tables[1]

    assert clo_table.rows[6].cells[0].text.strip() == "B3"
    assert clo_table.rows[6].cells[2].text.strip() == "CLO5"
    assert clo_table.rows[8].cells[0].text.strip() == "C1"
    assert clo_table.rows[8].cells[2].text.strip() == "CLO7"
    assert clo_table.rows[10].cells[0].text.strip() == "C3"
    assert clo_table.rows[10].cells[2].text.strip() == "CLO9"
    assert clo_table.rows[13].cells[0].text.strip() == "D3"
    assert clo_table.rows[13].cells[2].text.strip() == "CLO12"


def test_course_spec_assessment_heading_has_spacing_after_schedule_table():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))

    client = TestClient(app)
    response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    heading = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.strip() == "Methods of students’ assessment"
    )
    assert heading.paragraph_format.space_before is not None
    assert heading.paragraph_format.space_before.pt >= 12


def test_course_spec_resources_value_column_is_center_aligned():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))

    client = TestClient(app)
    response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    resources_table = document.tables[4]

    assert resources_table.rows[1].cells[2].paragraphs[0].alignment == WD_PARAGRAPH_ALIGNMENT.CENTER
    assert resources_table.rows[2].cells[2].paragraphs[0].alignment == WD_PARAGRAPH_ALIGNMENT.CENTER
    assert resources_table.rows[6].cells[2].paragraphs[0].alignment == WD_PARAGRAPH_ALIGNMENT.CENTER


def test_course_spec_removes_instructional_note_paragraphs():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))

    client = TestClient(app)
    response = client.post("/api/generate/course-spec", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    texts = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]

    assert "* The methods mentioned are examples, the organization may add and/or delete" not in texts
    assert (
        "* The list mentioned is an example, the institution may add and/or delete depending on the nature of the course"
        not in texts
    )


def test_assessment_matrix_and_blueprint_only_render_used_topics():
    ensure_assets()
    payload = sample_payload()

    client = TestClient(app)
    assessment_response = client.post("/api/generate/assessment-matrix", data={"payload": json.dumps(payload)})
    blueprint_response = client.post("/api/generate/blueprint-written", data={"payload": json.dumps(payload)})

    assert assessment_response.status_code == 200
    assert blueprint_response.status_code == 200

    assessment_document = Document(io.BytesIO(assessment_response.content))
    blueprint_document = Document(io.BytesIO(blueprint_response.content))

    assert len(assessment_document.tables[0].rows) == 6
    assert len(blueprint_document.tables[0].rows) == 6


def test_grouped_topic_docs_use_vertical_merges_for_topic_cells():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))

    client = TestClient(app)
    teaching_response = client.post("/api/generate/teaching-matrix", data={"payload": json.dumps(payload)})
    assessment_response = client.post("/api/generate/assessment-matrix", data={"payload": json.dumps(payload)})
    blueprint_response = client.post("/api/generate/blueprint-written", data={"payload": json.dumps(payload)})

    assert teaching_response.status_code == 200
    assert assessment_response.status_code == 200
    assert blueprint_response.status_code == 200

    teaching_document = Document(io.BytesIO(teaching_response.content))
    assessment_document = Document(io.BytesIO(assessment_response.content))
    blueprint_document = Document(io.BytesIO(blueprint_response.content))

    assert [teaching_document.tables[0].rows[row].cells[0].text for row in range(2, 6)] == [
        "Course orientation and AI history",
        "Course orientation and AI history",
        "Course orientation and AI history",
        "Course orientation and AI history",
    ]
    assert [assessment_document.tables[0].rows[row].cells[0].text for row in range(2, 6)] == [
        "Uninformed search",
        "Uninformed search",
        "Uninformed search",
        "Uninformed search",
    ]
    assert [blueprint_document.tables[0].rows[row].cells[0].text for row in range(2, 6)] == [
        "Uninformed search",
        "Uninformed search",
        "Uninformed search",
        "Uninformed search",
    ]


def test_course_report_inherits_assessment_timing_and_marks_from_main_assessment_methods():
    ensure_assets()
    payload = sample_payload()
    payload["assessments"][6]["timing"] = "Throughout semester"
    payload["assessments"][6]["percentage"] = "30"
    payload["assessments"][7]["timing"] = "Week 12"
    payload["assessments"][7]["percentage"] = "10"
    payload["course_report"]["assessments"] = [
        {"key": "exam1", "label": "Exam (1) Semester work", "date": "Wrong date", "marks": "999", "questions": "4", "clo_indexes": [0]},
        {"key": "exam2", "label": "Exam (2) Semester work", "date": "", "marks": "", "questions": "", "clo_indexes": []},
        {"key": "midterm", "label": "Midterm exam", "date": "", "marks": "", "questions": "", "clo_indexes": []},
        {"key": "final_practical", "label": "Final Practical Exam", "date": "", "marks": "", "questions": "", "clo_indexes": []},
        {"key": "final_oral", "label": "Final Oral Exam", "date": "", "marks": "", "questions": "", "clo_indexes": []},
        {"key": "final_written", "label": "Final written exam", "date": "", "marks": "", "questions": "", "clo_indexes": []},
        {"key": "field_training", "label": "Field training", "date": "Wrong field date", "marks": "999", "questions": "", "clo_indexes": []},
        {
            "key": "projects",
            "label": "Projects / Assignments / Portfolio / Logbook",
            "date": "Wrong project date",
            "marks": "999",
            "questions": "team project",
            "clo_indexes": [0],
        },
        {"key": "other", "label": "Other", "date": "", "marks": "", "questions": "", "clo_indexes": []},
    ]

    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    assessment_table = document.tables[3]
    assert assessment_table.rows[2].cells[1].text.strip() == "Week 5"
    assert assessment_table.rows[2].cells[2].text.strip() == "10"
    assert assessment_table.rows[8].cells[1].text.strip() == "Week 12"
    assert assessment_table.rows[8].cells[2].text.strip() == "10"
    assert assessment_table.rows[9].cells[1].text.strip() == "Throughout semester"
    assert assessment_table.rows[9].cells[2].text.strip() == "30"


def test_course_report_grade_percentage_row_uses_label_not_grade_count():
    ensure_assets()
    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(sample_payload())})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    results_table = document.tables[4]
    assert results_table.rows[9].cells[0].text.strip() == "Percentage"
    assert results_table.rows[9].cells[1].text.strip() == "10"
    assert results_table.rows[9].cells[5].text.strip() == "10"


def test_course_report_success_and_failure_values_render_on_their_label_rows():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))
    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    results_table = document.tables[4]

    assert results_table.rows[5].cells[0].text.strip().startswith("Percentage of success")
    assert results_table.rows[5].cells[4].text.strip() == "89.7"
    assert results_table.rows[6].cells[0].text.strip() == ""

    assert results_table.rows[11].cells[0].text.strip() == "Total number of students who failed the exams:"
    assert results_table.rows[11].cells[4].text.strip() == "6"

    assert results_table.rows[12].cells[0].text.strip().startswith("Percentage of failure")
    assert results_table.rows[12].cells[4].text.strip() == "10.3"
    assert STUDENT_RESULTS_COMMENT_LABEL in results_table.rows[13].cells[0].text
    assert payload["course_report"]["student_results_comment"] in results_table.rows[13].cells[0].text

    failure_total_run = next(
        run for run in results_table.rows[11].cells[0].paragraphs[0].runs if run.text.strip()
    )
    failure_pct_run = next(
        run for run in results_table.rows[12].cells[0].paragraphs[0].runs if run.text.strip()
    )
    assert failure_pct_run.bold == failure_total_run.bold
    assert failure_pct_run.font.size == failure_total_run.font.size
    assert failure_pct_run.font.name == "Arial Body"


def test_course_report_assessment_table_removes_instructional_template_note():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))
    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    assessment_table = document.tables[3]
    comment_row_text = assessment_table.rows[11].cells[0].text.strip()

    assert "The methods mentioned are examples" not in comment_row_text
    assert ASSESSMENT_COMMENT_LABEL in comment_row_text
    assert payload["course_report"]["assessment_comment"] in comment_row_text


def test_course_report_dev_plan_table_numbers_visible_rows():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))
    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    dev_table = document.tables[6]

    assert dev_table.rows[1].cells[0].text.strip() == "1"
    assert dev_table.rows[2].cells[0].text.strip() == "2"
    assert dev_table.rows[3].cells[0].text.strip() == "3"
    assert dev_table.rows[4].cells[0].text.strip() == "4"


def test_course_report_restores_student_results_comment_heading():
    ensure_assets()
    payload = json.loads((BASE_DIR / "sample-data" / "full-app-test.json").read_text(encoding="utf-8"))
    client = TestClient(app)
    response = client.post("/api/generate/course-report", data={"payload": json.dumps(payload)})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    results_table = document.tables[4]
    comment_cell = results_table.rows[13].cells[0]

    assert STUDENT_RESULTS_COMMENT_LABEL in comment_cell.text
    assert payload["course_report"]["student_results_comment"] in comment_cell.text
    assert comment_cell.paragraphs[0].alignment == WD_PARAGRAPH_ALIGNMENT.LEFT
    assert comment_cell.paragraphs[1].alignment == WD_PARAGRAPH_ALIGNMENT.LEFT

    texts = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    assert STUDENT_RESULTS_COMMENT_LABEL not in texts
    assert payload["course_report"]["student_results_comment"] not in texts


def test_course_matrix_uses_program_specific_catalog_columns():
    ensure_assets()
    bdi_columns = course_matrix_columns_for_program("Biomedical Informatics Program")
    ce_columns = course_matrix_columns_for_program("Computer Engineering Program")

    assert ("b10", "B10") in bdi_columns
    assert ("c13", "C13") in bdi_columns
    assert ("a5", "A5") in ce_columns
    assert ("a6", "A6") not in ce_columns


def test_course_matrix_renders_clean_checkmarks_without_mojibake():
    ensure_assets()
    client = TestClient(app)
    response = client.post("/api/generate/course-matrix", data={"payload": json.dumps(sample_payload())})

    assert response.status_code == 200
    document_xml = xml_parts(response.content)["word/document.xml"]
    assert "Ã¢Å“â€œ" not in document_xml
    assert "✓" in document_xml

    document = Document(io.BytesIO(response.content))
    matrix_table = document.tables[0]
    assert matrix_table.rows[3].cells[2].text.strip() == "✓"


def test_generated_matrix_signature_lines_stay_in_one_pagination_block():
    ensure_assets()
    client = TestClient(app)
    response = client.post("/api/generate/course-matrix", data={"payload": json.dumps(sample_payload())})

    assert response.status_code == 200
    document = Document(io.BytesIO(response.content))
    signature_paragraph = next(
        paragraph for paragraph in document.paragraphs if "Course Director:" in paragraph.text
    )

    assert "Head of Division:" in signature_paragraph.text
    assert "Head of Department:" in signature_paragraph.text
    assert "Date of Approval:" in signature_paragraph.text
    assert signature_paragraph.paragraph_format.keep_together is True


def test_catalogs_include_all_latest_programs_courses_and_complete_outcomes():
    ensure_assets()
    catalogs = build_catalogs()

    programs = {program["name"]: program for program in catalogs["programs"]}
    assert len(programs) == 7
    assert len(catalogs["courses"]) == 479
    assert all(program["missingStandardDescriptions"] == [] for program in programs.values())
    assert {program["id"] for program in programs.values()} == {"aie", "ais", "bdi", "ce", "cs", "git", "se"}

    aie_a1 = next(
        code
        for group in programs["Artificial Intelligence Engineering Program"]["standards"]
        for code in group["codes"]
        if code["label"] == "A1"
    )
    assert aie_a1["description"]
    assert aie_a1["sourceCode"] == "8.3.1-a"

    cs = programs["Computer Science Program"]
    cs_codes = {code["label"] for group in cs["standards"] for code in group["codes"]}
    assert {"A8", "B10", "C13"}.issubset(cs_codes)

    aie111 = next(course for course in catalogs["courses"] if course["program_id"] == "aie" and course["course_code"] == "AIE111")
    assert aie111["qualification_outcomes"]
    assert aie111["source"].startswith("Full Qualification Description")


def test_program_qa_framework_exposes_all_standards_and_indicators():
    client = TestClient(app)
    response = client.get("/api/qa/frameworks/program")

    assert response.status_code == 200
    framework = response.json()
    assert framework["id"] == "naqaae-program-accreditation-2025"
    assert framework["standardCount"] == 7
    assert framework["indicatorCount"] == 34
    assert framework["requirementCount"] == 110
    assert framework["verificationSources"] == ["LATEST FILES/Quality Assurance.docx"]
    assert len(framework["standards"]) == 7
    assert sum(len(standard["indicators"]) for standard in framework["standards"]) == 34

    indicator_ids = {
        indicator["id"]
        for standard in framework["standards"]
        for indicator in standard["indicators"]
    }
    assert len(indicator_ids) == 34

    course_report_indicator = next(
        indicator
        for standard in framework["standards"]
        for indicator in standard["indicators"]
        if indicator["id"] == "PROG-07-03"
    )
    assert course_report_indicator["linkedModules"] == ["course-file"]
    assert len(course_report_indicator["requirements"]) == 3


def test_institutional_qa_framework_exposes_all_standards_indicators_and_requirements():
    client = TestClient(app)
    response = client.get("/api/qa/frameworks/institutional")

    assert response.status_code == 200
    framework = response.json()
    assert framework["id"] == "naqaae-institutional-accreditation-2025"
    assert framework["standardCount"] == 12
    assert framework["indicatorCount"] == 54
    assert framework["requirementCount"] == 151
    assert framework["verificationSources"] == ["LATEST FILES/Quality Assurance.docx"]
    assert len(framework["standards"]) == 12
    assert all(indicator["requirements"] for standard in framework["standards"] for indicator in standard["indicators"])


def test_institutional_qa_register_is_landscape_and_reports_empty_indicators_as_missing():
    client = TestClient(app)
    workspace = {
        "id": "default-institutional-workspace",
        "version": "1",
        "frameworkId": "naqaae-institutional-accreditation-2025",
        "faculty": "Faculty of Computer Science and Engineering",
        "program": "",
        "academicYear": "2026/2027",
        "verifierName": "QA Reviewer",
        "indicatorResponses": {},
        "evidence": {},
    }
    response = client.post(
        "/api/qa/generate",
        data={
            "framework_type": "institutional",
            "selection_type": "all",
            "selection_id": "",
            "workspace": json.dumps(workspace),
        },
    )

    assert response.status_code == 200
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    register_bytes = archive.read("00-Index/Accreditation Evidence Register.docx")
    register = Document(io.BytesIO(register_bytes))

    assert register.sections[0].orientation == WD_ORIENT.LANDSCAPE
    assert "Programme" not in [row.cells[0].text.strip() for row in register.tables[0].rows]
    assert register.tables[1].rows[1].cells[2].text.strip() == "Missing"


def test_qa_complete_package_contains_register_structure_and_uploaded_evidence():
    client = TestClient(app)
    framework = client.get("/api/qa/frameworks/program").json()
    indicator = framework["standards"][0]["indicators"][0]
    requirement = indicator["requirements"][0]
    workspace = {
        "id": "default-program-workspace",
        "version": "1",
        "frameworkId": framework["id"],
        "faculty": "Faculty of Computer Science and Engineering",
        "program": "Artificial Intelligence Engineering Program",
        "academicYear": "2026/2027",
        "verifierName": "QA Reviewer",
        "indicatorResponses": {
            indicator["id"]: {
                "indicatorId": indicator["id"],
                "narrative": "The approved evidence is attached.",
                "requirements": {
                    requirement["id"]: {
                        "notes": "Faculty council approval.",
                        "evidenceIds": ["evidence-test"],
                        "notApplicable": False,
                        "notApplicableReason": "",
                    }
                },
                "verifiedAt": "2026-08-08T10:00:00Z",
                "verificationNote": "Checked",
            }
        },
        "evidence": {
            "evidence-test": {
                "id": "evidence-test",
                "blobId": "blob-test",
                "source": "upload",
                "fileName": "approval.pdf",
                "mimeType": "application/pdf",
                "size": 13,
                "sha256": "test",
                "academicYear": "2026/2027",
                "requirementIds": [requirement["id"]],
                "createdAt": "2026-08-08T10:00:00Z",
                "version": 1,
            }
        },
        "createdAt": "2026-08-08T10:00:00Z",
        "updatedAt": "2026-08-08T10:00:00Z",
    }

    response = client.post(
        "/api/qa/generate",
        data={
            "framework_type": "program",
            "selection_type": "indicator",
            "selection_id": indicator["id"],
            "workspace": json.dumps(workspace),
        },
        files={"evidence_evidence-test": ("approval.pdf", b"proof content", "application/pdf")},
    )

    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        assert "00-Index/Accreditation Evidence Register.docx" in names
        assert "00-Index/Workspace.json" in names
        assert any(name.endswith("/Indicator Summary.json") for name in names)
        assert any(name.endswith("/approval.pdf") for name in names)
