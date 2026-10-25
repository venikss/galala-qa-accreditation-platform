"""Snapshot-based adapters for the six retained course document generators."""
from __future__ import annotations

import hashlib
from copy import deepcopy
import io
import json
import zipfile

from backend.documents.errors import DocumentError
from backend.documents.pdf import convert_to_pdf
from backend.generators import assessment_matrix, blueprint_written, course_matrix, course_report, course_spec, teaching_matrix
from backend.generators.common import DEFAULT_LOGO_PATH, doc_name, enforce_valid
from backend.models.course_data import FullCourseData

GENERATORS = {
    "course-spec": (course_spec, "", "course_spec"),
    "course-report": (course_report, " - CourseReport", "course_report"),
    "course-matrix": (course_matrix, " - Matrix", "matrices"),
    "teaching-matrix": (teaching_matrix, " - Teaching Matrix", "matrices"),
    "assessment-matrix": (assessment_matrix, " - Assessment Matrix", "matrices"),
    "blueprint-written": (blueprint_written, " - Blueprint Written", "blueprint_written"),
}


def course_artifact(job):
    from backend.apps.publishing.tasks import canonical_bytes, read_evidence, safe_filename
    from backend.main import PACKAGE_FOLDER_NAMES, unique_zip_path, zip_directory_entry
    snapshot=getattr(job,'frozen_snapshot',None) or job.snapshot
    payload = snapshot.payload
    course = next((x for x in payload.get("courses", []) if str(x["id"]) == str(job.course_id)), None)
    if course is None:
        raise DocumentError("missing_course", "The selected course is not in the frozen study.")
    try:
        data = FullCourseData.model_validate(course["payload"])
        data.export_context = {'approved': bool(snapshot.approved), 'revision': course['revision'], 'snapshot': str(snapshot.pk), 'actions': payload.get('actions', [])}
        enforce_valid(data, document_key="all" if job.kind == "course-package" else job.kind)
    except Exception as exc:
        raise DocumentError("invalid_course", "The frozen course data does not satisfy document requirements.") from exc
    if not DEFAULT_LOGO_PATH.exists():
        raise DocumentError("logo_unavailable", "The default university logo has not been prepared.")
    logo = DEFAULT_LOGO_PATH.read_bytes()
    from backend.documents.registry import source_registry
    current_sources = [x for x in source_registry() if x["id"].startswith("course-")]
    pinned = {x["id"]: x for x in payload.get("template_registry", [])}
    for source in current_sources:
        if not source["available"] or (pinned and (source["id"] not in pinned or pinned[source["id"]].get("sha256") != source["sha256"])):
            raise DocumentError("template_integrity_failed", "A retained course template differs from the frozen study source.")
    manifest = {"schema": "galala-course-package/v1", "snapshot_id": str(snapshot.pk), "source_snapshot_sha256": snapshot.content_hash,
                "course_id": str(job.course_id), "course_revision": course["revision"], "approved": bool(snapshot.approved), "templates": current_sources, "sources": data.sources, "policy": data.policy, "examinations": [{"id": e.get("id"), "assessment_key": e.get("assessment_key"), "title": e.get("title")} for e in data.examinations], "workflow": payload.get("workflow", payload.get("course_workflow", {})), "files": []}
    if job.kind != "course-package":
        generator, _, _ = GENERATORS[job.kind]
        content = generator.generate(data, logo)
        if job.format == "pdf":
            content = convert_to_pdf(content)
        manifest["files"] = [{"path": f"{job.kind}.{job.format}", "size": len(content), "sha256": hashlib.sha256(content).hexdigest()}]
        return content, manifest, job.format
    # Supporting references are stored separately from editable course fields.
    references = deepcopy(course["payload"].get("_supporting_evidence", {}))
    if not isinstance(references, dict):
        raise DocumentError("invalid_course_evidence", "The course supporting-evidence references are malformed.")
    if any(not isinstance(items, list) or any(not isinstance(item, dict) or not item.get("version_id") for item in items) for items in references.values()):
        raise DocumentError("invalid_course_evidence", "The course supporting-evidence references are malformed.")
    for exam in data.examinations:
        for reference in exam.get("evidence", []):
            if not isinstance(reference, dict) or not reference.get("version_id"):
                raise DocumentError("invalid_course_evidence", "Examination evidence references are malformed.")
            folder = "blueprint_written"
            if not any(str(x.get("version_id")) == str(reference["version_id"]) for x in references.get(folder, [])):
                references.setdefault(folder, []).append(reference)
    ids = {str(item["version_id"]) for values in references.values() for item in values}
    evidence = []
    for item in payload.get("evidence", []):
        versions = [x for x in item.get("versions", []) if str(x["id"]) in ids]
        if versions:
            evidence.append({**item, "versions": versions})
    blobs = read_evidence({"evidence": evidence}, job.study_id, getattr(job,"workspace_id",None))
    if set(blobs) != ids:
        raise DocumentError("missing_course_evidence", "A course supporting file is missing from the frozen study.")
    versions = {str(v["id"]): v for item in evidence for v in item["versions"]}
    entries = {}
    used = set()
    for key, (generator, suffix, folder) in GENERATORS.items():
        path = unique_zip_path(used, PACKAGE_FOLDER_NAMES[folder], doc_name(data, suffix))
        entries[path] = generator.generate(data, logo)
    if data.timetable:
        from backend.generators.semester_schedule import generate
        path = unique_zip_path(used, PACKAGE_FOLDER_NAMES['semester_schedule'], doc_name(data, ' - Semester Schedule'))
        entries[path] = generate(data, logo)
    for folder_key, values in references.items():
        if folder_key not in PACKAGE_FOLDER_NAMES:
            raise DocumentError("invalid_course_evidence", "An unknown supporting-document folder was referenced.")
        for reference in values:
            key = str(reference["version_id"])
            version = versions[str(key)]
            path = unique_zip_path(used, PACKAGE_FOLDER_NAMES[folder_key], safe_filename(version["original_name"]))
            entries[path] = blobs[str(key)]
    entries["course.json"] = canonical_bytes(course)
    for path, raw in entries.items():
        manifest["files"].append({"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)})
    if sum(len(raw) for raw in entries.values()) > 100 * 1024 * 1024:
        raise DocumentError("package_too_large", "The course package exceeds its total output size limit.")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder in PACKAGE_FOLDER_NAMES.values():
            zip_directory_entry(archive, folder)
        for path, raw in entries.items():
            archive.writestr(path, raw)
        archive.writestr("manifest.json", canonical_bytes(manifest))
    return output.getvalue(), manifest, "zip"
