from __future__ import annotations

import io
import json
import zipfile
from urllib.parse import quote
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi import HTTPException
from pydantic import ValidationError

from backend.generators import assessment_matrix
from backend.generators import blueprint_written
from backend.generators import course_matrix
from backend.generators import course_report
from backend.generators import course_spec
from backend.generators import teaching_matrix
from backend.generators.common import (
    doc_name,
    enforce_valid,
    load_logo_bytes,
    make_zip_filename,
    sanitize_filename,
)
from backend.generators.ooxml_helpers import (
    repeat_table_header,
    set_cell_text,
    set_column_width,
    set_table_fixed_layout,
)
from backend.models.course_data import FullCourseData

BASE_DIR = Path(__file__).resolve().parents[1]
DIST_DIR = BASE_DIR / "frontend" / "dist"
QA_FRAMEWORK_PATHS = {
    "program": BASE_DIR / "frameworks" / "program-accreditation-2025.json",
    "institutional": BASE_DIR / "frameworks" / "institutional-accreditation-2025.json",
}

app = FastAPI(title="Galala Quality Assurance System")

PACKAGE_FOLDER_NAMES = {
    "course_spec": "1-Course specification",
    "course_report": "2-Course report",
    "curriculum_vitae": "3-Curriculum vitae (CV)",
    "semester_schedule": "4-Semester schedule",
    "office_hours": "5-Office hours",
    "matrices": "6-Matrices",
    "student_assignments": "7-Samples from student's assignments",
    "blueprint_written": "8-Blueprint for written exams",
    "practical_exam_rubrics": "9-Rubrics for practical exam",
    "coursework_results": "10-Student's coursework results",
    "student_feedback": "11-Student's feedback",
    "past_exams": "12-Course exams (past 3 years)",
    "model_answers": "13-Exam's model answers",
}

SUPPORTING_UPLOAD_FIELDS = {
    "supporting_curriculum_vitae": PACKAGE_FOLDER_NAMES["curriculum_vitae"],
    "supporting_semester_schedule": PACKAGE_FOLDER_NAMES["semester_schedule"],
    "supporting_office_hours": PACKAGE_FOLDER_NAMES["office_hours"],
    "supporting_student_assignments": PACKAGE_FOLDER_NAMES["student_assignments"],
    "supporting_practical_exam_rubrics": PACKAGE_FOLDER_NAMES["practical_exam_rubrics"],
    "supporting_coursework_results": PACKAGE_FOLDER_NAMES["coursework_results"],
    "supporting_student_feedback": PACKAGE_FOLDER_NAMES["student_feedback"],
    "supporting_past_exams": PACKAGE_FOLDER_NAMES["past_exams"],
    "supporting_model_answers": PACKAGE_FOLDER_NAMES["model_answers"],
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def parse_payload(payload: str) -> FullCourseData:
    try:
        return FullCourseData.model_validate_json(payload)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Invalid course data.") from exc


def attachment_header(filename: str) -> str:
    """RFC 5987 permits Arabic names without putting Unicode in HTTP headers."""
    return f"attachment; filename=download; filename*=UTF-8''{quote(filename, safe='')}"


def docx_response(content: bytes, filename: str) -> StreamingResponse:
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": attachment_header(filename)},
    )


def zip_directory_entry(zip_file: zipfile.ZipFile, folder_name: str) -> None:
    info = zipfile.ZipInfo(f"{folder_name}/")
    info.external_attr = 0o755 << 16
    zip_file.writestr(info, b"")


def unique_zip_path(used_paths: set[str], folder_name: str, filename: str) -> str:
    candidate = f"{folder_name}/{sanitize_filename(filename)}"
    if candidate not in used_paths:
        used_paths.add(candidate)
        return candidate

    stem, dot, suffix = sanitize_filename(filename).partition(".")
    counter = 2
    while True:
        next_name = f"{stem} ({counter})"
        if dot:
            next_name = f"{next_name}.{suffix}"
        candidate = f"{folder_name}/{next_name}"
        if candidate not in used_paths:
            used_paths.add(candidate)
            return candidate
        counter += 1


def is_upload_file(value: object) -> bool:
    return hasattr(value, "filename") and hasattr(value, "read")


def load_qa_framework(framework_type: str) -> dict[str, object] | None:
    path = QA_FRAMEWORK_PATHS.get(framework_type)
    if not path or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def qa_indicator_lookup(framework: dict[str, object]) -> dict[str, tuple[dict[str, object], dict[str, object]]]:
    lookup: dict[str, tuple[dict[str, object], dict[str, object]]] = {}
    for standard in framework.get("standards", []):
        for indicator in standard.get("indicators", []):
            lookup[str(indicator["id"])] = (standard, indicator)
    return lookup


def qa_register_document(
    framework: dict[str, object],
    workspace: dict[str, object],
    indicator_ids: list[str],
) -> bytes:
    lookup = qa_indicator_lookup(framework)
    document = Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(0.5)
    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)

    heading = document.add_heading("Accreditation Evidence Register", level=0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = document.add_paragraph(str(framework.get("titleEn") or ""))
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].bold = True
    subtitle.runs[0].font.name = "Arial"
    arabic_title = document.add_paragraph(str(framework.get("titleAr") or ""))
    arabic_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if arabic_title.runs:
        arabic_title.runs[0].font.name = "Arial"

    identity = document.add_table(rows=0, cols=2)
    identity.style = "Table Grid"
    identity_rows = [
        ("Faculty", workspace.get("faculty", "")),
        ("Academic year", workspace.get("academicYear", "")),
        ("Verifier", workspace.get("verifierName", "")),
    ]
    if framework.get("type") == "program":
        identity_rows.insert(1, ("Programme", workspace.get("program", "")))
    for label, value in identity_rows:
        cells = identity.add_row().cells
        set_cell_text(cells[0], label, bold=True, align="left", font_size=9, shading="E8EEF7", font_name="Arial")
        set_cell_text(cells[1], str(value or ""), align="left", font_size=9, font_name="Arial")
    set_table_fixed_layout(identity)
    set_column_width(identity, 0, Inches(1.7))
    set_column_width(identity, 1, Inches(8.8))

    document.add_heading("Evidence register", level=1)
    table = document.add_table(rows=1, cols=6)
    table.style = "Table Grid"
    set_table_fixed_layout(table)
    for column_index, width in enumerate((1.6, 3.35, 0.8, 2.0, 0.75, 1.9)):
        set_column_width(table, column_index, Inches(width))
    headers = ["Standard", "Indicator", "Status", "Narrative", "Requirements", "Evidence files"]
    for index, label in enumerate(headers):
        set_cell_text(table.rows[0].cells[index], label, bold=True, font_size=8, shading="DDE6F6", font_name="Arial")
    repeat_table_header(table.rows[0])

    responses = workspace.get("indicatorResponses", {})
    evidence = workspace.get("evidence", {})
    for indicator_id in indicator_ids:
        standard, indicator = lookup[indicator_id]
        response = responses.get(indicator_id, {})
        requirements = response.get("requirements", {})
        evidence_ids = {
            evidence_id
            for requirement in requirements.values()
            for evidence_id in requirement.get("evidenceIds", [])
        }
        required_definitions = [item for item in indicator.get("requirements", []) if item.get("required", True)]
        required_total = len(required_definitions)
        satisfied = sum(
            1
            for definition in required_definitions
            if (requirement := requirements.get(definition["id"], {})).get("evidenceIds")
            or (definition.get("inputMode") == "form" and requirement.get("notes", "").strip())
            or (requirement.get("notApplicable") and requirement.get("notApplicableReason", "").strip())
        )
        has_content = bool(str(response.get("narrative", "")).strip()) or satisfied > 0
        if required_total > 0 and satisfied >= required_total:
            status = "Ready"
        elif has_content:
            status = "In progress"
        else:
            status = "Missing"
        row = table.add_row().cells
        standard_text = f"{standard.get('code', '')} - {standard.get('titleEn', '')}"
        indicator_text = f"{indicator.get('code', '')} - {indicator.get('titleEn', '')}"
        indicator_is_arabic = any("\u0600" <= char <= "\u06ff" for char in indicator_text)
        set_cell_text(row[0], standard_text, align="left", font_size=7, font_name="Arial")
        set_cell_text(
            row[1],
            indicator_text,
            align="right" if indicator_is_arabic else "left",
            font_size=7,
            font_name="Arial",
        )
        set_cell_text(row[2], status, font_size=7, font_name="Arial")
        set_cell_text(row[3], str(response.get("narrative", "")), align="left", font_size=7, font_name="Arial")
        set_cell_text(row[4], f"{satisfied}/{required_total}", font_size=7, font_name="Arial")
        file_names = "\n".join(
            str(evidence[evidence_id].get("fileName", ""))
            for evidence_id in sorted(evidence_ids)
            if evidence_id in evidence
        )
        set_cell_text(row[5], file_names, align="left", font_size=7, font_name="Arial")

    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


def qa_package_filename(workspace: dict[str, object], framework_type: str) -> str:
    subject = workspace.get("program") if framework_type == "program" else workspace.get("faculty")
    return sanitize_filename(f"{subject or 'Galala'} - {framework_type.title()} Accreditation Package.zip")


def validate_qa_workspace(workspace: object) -> bool:
    if not isinstance(workspace, dict):
        return False
    evidence = workspace.get("evidence", {})
    responses = workspace.get("indicatorResponses", {})
    if not isinstance(evidence, dict) or not isinstance(responses, dict):
        return False
    if any(not isinstance(item, dict) for item in evidence.values()):
        return False
    for response in responses.values():
        if not isinstance(response, dict) or not isinstance(response.get("requirements", {}), dict):
            return False
        for item in response.get("requirements", {}).values():
            if not isinstance(item, dict) or not isinstance(item.get("evidenceIds", []), list):
                return False
            if any(not isinstance(key, str) for key in item.get("evidenceIds", [])):
                return False
            if not isinstance(item.get("notes", ""), str) or not isinstance(item.get("notApplicableReason", ""), str):
                return False
    return True


@app.get("/api/health")
async def health() -> JSONResponse:
    templates_ok = (
        (BASE_DIR / "backend" / "templates" / "CourseSpec_Template.docx").exists()
        and (BASE_DIR / "backend" / "templates" / "CourseReport_Template.docx").exists()
    )
    return JSONResponse(
        {
            "status": "ok",
            "templates_ready": templates_ok,
            "qa_framework_ready": all(path.exists() for path in QA_FRAMEWORK_PATHS.values()),
            "qa_frameworks_ready": {
                framework_type: path.exists() for framework_type, path in QA_FRAMEWORK_PATHS.items()
            },
        }
    )


@app.get("/api/qa/frameworks/{framework_type}")
async def qa_framework(framework_type: str) -> JSONResponse:
    framework = load_qa_framework(framework_type)
    if not framework:
        return JSONResponse({"detail": f"{framework_type.title()} QA framework is not available."}, status_code=404)
    return JSONResponse(framework)


@app.post("/api/qa/generate")
async def generate_qa_package(request: Request) -> StreamingResponse:
    form = await request.form()
    framework_type = str(form.get("framework_type") or "program")
    selection_type = str(form.get("selection_type") or "all")
    selection_id = str(form.get("selection_id") or "")
    raw_workspace = form.get("workspace")
    if not isinstance(raw_workspace, str):
        return JSONResponse({"detail": "Missing workspace form field."}, status_code=422)
    try:
        workspace = json.loads(raw_workspace)
    except json.JSONDecodeError:
        return JSONResponse({"detail": "Workspace JSON is invalid."}, status_code=422)
    if not validate_qa_workspace(workspace):
        return JSONResponse({"detail": "Workspace fields have invalid types."}, status_code=422)

    framework = load_qa_framework(framework_type)
    if not framework:
        return JSONResponse({"detail": "The requested accreditation framework is unavailable."}, status_code=404)
    lookup = qa_indicator_lookup(framework)
    if selection_type == "indicator":
        indicator_ids = [selection_id] if selection_id in lookup else []
    elif selection_type == "standard":
        indicator_ids = [
            indicator_id
            for indicator_id, (standard, _) in lookup.items()
            if standard.get("id") == selection_id
        ]
    elif selection_type == "all":
        indicator_ids = list(lookup)
    else:
        return JSONResponse({"detail": "Invalid selection type."}, status_code=422)
    if not indicator_ids:
        return JSONResponse({"detail": "The selected standard or indicator was not found."}, status_code=422)

    bundle = io.BytesIO()
    used_paths: set[str] = set()
    evidence_records = workspace.get("evidence", {})
    indicator_responses = workspace.get("indicatorResponses", {})
    # The legacy endpoint remains a draft exporter. Browser claims never grant approval.
    scoped_responses = {key: {**value, "verifiedAt": "", "verificationNote": ""}
                        for key, value in indicator_responses.items() if key in indicator_ids}
    linked_ids = {key for response in scoped_responses.values()
                  for requirement in response.get("requirements", {}).values()
                  for key in requirement.get("evidenceIds", [])}
    upload_bytes = {}
    total_size = 0
    for key in sorted(linked_ids):
        upload = form.get(f"evidence_{key}")
        if key not in evidence_records or not is_upload_file(upload):
            return JSONResponse({"detail": f"Missing evidence: {key}"}, status_code=422)
        content = await upload.read(25 * 1024 * 1024 + 1)
        total_size += len(content)
        if not content or len(content) > 25 * 1024 * 1024 or total_size > 100 * 1024 * 1024:
            return JSONResponse({"detail": "Evidence is empty or exceeds package limits."}, status_code=422)
        upload_bytes[key] = content
    workspace = {**workspace, "indicatorResponses": scoped_responses,
                 "evidence": {key: evidence_records[key] for key in linked_ids},
                 "verifierName": ""}
    indicator_responses = scoped_responses
    scoped_standards = [{**standard, "indicators": [item for item in standard["indicators"]
                         if item["id"] in indicator_ids]} for standard in framework["standards"]]
    scoped_standards = [item for item in scoped_standards if item["indicators"]]
    scoped_framework = {**framework, "standards": scoped_standards,
                        "standardCount": len(scoped_standards), "indicatorCount": len(indicator_ids),
                        "requirementCount": sum(len(ind["requirements"]) for st in scoped_standards for ind in st["indicators"])}
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zip_file:
        zip_file.writestr(
            unique_zip_path(used_paths, "00-Index", "Accreditation Evidence Register.docx"),
            qa_register_document(framework, workspace, indicator_ids),
        )
        zip_file.writestr(
            unique_zip_path(used_paths, "00-Index", "Workspace.json"),
            json.dumps(
                {"framework": scoped_framework, "workspace": workspace, "selectionType": selection_type, "selectionId": selection_id, "approval": "draft-unverified"},
                ensure_ascii=False,
                indent=2,
            ).encode("utf-8"),
        )

        created_folders: set[str] = set()
        for indicator_id in indicator_ids:
            standard, indicator = lookup[indicator_id]
            standard_folder = sanitize_filename(
                f"{int(standard.get('order', 0)):02d}-{standard.get('titleEn') or standard.get('titleAr')}"
            )
            indicator_folder = sanitize_filename(
                f"{int(indicator.get('order', 0)):02d}-{indicator.get('titleEn') or indicator.get('titleAr')}"
            )
            folder_name = f"{standard_folder}/{indicator_folder}"
            if folder_name not in created_folders:
                zip_directory_entry(zip_file, folder_name)
                created_folders.add(folder_name)

            response = indicator_responses.get(indicator_id, {})
            summary = {
                "indicator": indicator,
                "response": response,
            }
            zip_file.writestr(
                unique_zip_path(used_paths, folder_name, "Indicator Summary.json"),
                json.dumps(summary, ensure_ascii=False, indent=2).encode("utf-8"),
            )

            linked_evidence_ids = {
                evidence_id
                for requirement in response.get("requirements", {}).values()
                for evidence_id in requirement.get("evidenceIds", [])
            }
            for evidence_id in linked_evidence_ids:
                record = evidence_records.get(evidence_id)
                zip_file.writestr(
                    unique_zip_path(used_paths, folder_name, str(record.get("fileName") or "evidence")),
                    upload_bytes[evidence_id],
                )

    bundle.seek(0)
    return StreamingResponse(
        bundle,
        media_type="application/zip",
        headers={"Content-Disposition": attachment_header(qa_package_filename(workspace, framework_type))},
    )


@app.post("/api/generate/course-spec")
async def generate_course_spec(
    payload: str = Form(...), logo: UploadFile | None = File(default=None)
) -> StreamingResponse:
    data = parse_payload(payload)
    docx_bytes = course_spec.generate(data, await load_logo_bytes(logo))
    return docx_response(docx_bytes, doc_name(data, ""))


@app.post("/api/generate/course-report")
async def generate_course_report(
    payload: str = Form(...), logo: UploadFile | None = File(default=None)
) -> StreamingResponse:
    data = parse_payload(payload)
    docx_bytes = course_report.generate(data, await load_logo_bytes(logo))
    return docx_response(docx_bytes, doc_name(data, " - CourseReport"))


@app.post("/api/generate/course-matrix")
async def generate_course_matrix(
    payload: str = Form(...), logo: UploadFile | None = File(default=None)
) -> StreamingResponse:
    data = parse_payload(payload)
    docx_bytes = course_matrix.generate(data, await load_logo_bytes(logo))
    return docx_response(docx_bytes, doc_name(data, " - Matrix"))


@app.post("/api/generate/teaching-matrix")
async def generate_teaching_matrix(
    payload: str = Form(...), logo: UploadFile | None = File(default=None)
) -> StreamingResponse:
    data = parse_payload(payload)
    docx_bytes = teaching_matrix.generate(data, await load_logo_bytes(logo))
    return docx_response(docx_bytes, doc_name(data, " - Teaching Matrix"))


@app.post("/api/generate/assessment-matrix")
async def generate_assessment_matrix(
    payload: str = Form(...), logo: UploadFile | None = File(default=None)
) -> StreamingResponse:
    data = parse_payload(payload)
    docx_bytes = assessment_matrix.generate(data, await load_logo_bytes(logo))
    return docx_response(docx_bytes, doc_name(data, " - Assessment Matrix"))


@app.post("/api/generate/blueprint-written")
async def generate_blueprint_written(
    payload: str = Form(...), logo: UploadFile | None = File(default=None)
) -> StreamingResponse:
    data = parse_payload(payload)
    docx_bytes = blueprint_written.generate(data, await load_logo_bytes(logo))
    return docx_response(docx_bytes, doc_name(data, " - Blueprint Written"))


@app.post("/api/generate/all")
async def generate_all(request: Request) -> StreamingResponse:
    form = await request.form()
    payload = form.get("payload")
    if not isinstance(payload, str):
        return JSONResponse({"detail": "Missing payload form field."}, status_code=422)

    logo = form.get("logo")
    logo_bytes = await load_logo_bytes(logo if is_upload_file(logo) else None)
    data = enforce_valid(parse_payload(payload), document_key="all")
    bundle = io.BytesIO()
    used_paths: set[str] = set()
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for folder_name in PACKAGE_FOLDER_NAMES.values():
            zip_directory_entry(zip_file, folder_name)

        generated_files = [
            (PACKAGE_FOLDER_NAMES["course_spec"], doc_name(data, ""), course_spec.generate(data, logo_bytes)),
            (
                PACKAGE_FOLDER_NAMES["course_report"],
                doc_name(data, " - CourseReport"),
                course_report.generate(data, logo_bytes),
            ),
            (
                PACKAGE_FOLDER_NAMES["matrices"],
                doc_name(data, " - Matrix"),
                course_matrix.generate(data, logo_bytes),
            ),
            (
                PACKAGE_FOLDER_NAMES["matrices"],
                doc_name(data, " - Teaching Matrix"),
                teaching_matrix.generate(data, logo_bytes),
            ),
            (
                PACKAGE_FOLDER_NAMES["matrices"],
                doc_name(data, " - Assessment Matrix"),
                assessment_matrix.generate(data, logo_bytes),
            ),
            (
                PACKAGE_FOLDER_NAMES["blueprint_written"],
                doc_name(data, " - Blueprint Written"),
                blueprint_written.generate(data, logo_bytes),
            ),
        ]

        if data.timetable:
            from backend.generators.semester_schedule import generate
            generated_files.append((PACKAGE_FOLDER_NAMES["semester_schedule"], doc_name(data, " - Semester Schedule"), generate(data, logo_bytes)))

        for folder_name, filename, content in generated_files:
            zip_file.writestr(unique_zip_path(used_paths, folder_name, filename), content)

        for field_name, folder_name in SUPPORTING_UPLOAD_FIELDS.items():
            for upload in form.getlist(field_name):
                if not is_upload_file(upload) or not upload.filename:
                    continue
                zip_file.writestr(
                    unique_zip_path(used_paths, folder_name, upload.filename),
                    await upload.read(),
                )
    bundle.seek(0)
    return StreamingResponse(
        bundle,
        media_type="application/zip",
        headers={"Content-Disposition": attachment_header(make_zip_filename(data))},
    )


if DIST_DIR.exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            return HTMLResponse(status_code=404, content="Not Found")
        candidate = (DIST_DIR / full_path).resolve()
        if not candidate.is_relative_to(DIST_DIR.resolve()):
            return HTMLResponse(status_code=404, content="Not Found")
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")
