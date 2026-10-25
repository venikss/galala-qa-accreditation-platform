"""Versioned source registry. Original templates are never rewritten by generators."""
from __future__ import annotations

import hashlib
from pathlib import Path
from backend.apps.frameworks.presentation import template_display_name

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "institutional-self-study": {
        "filename": "نموذج الدراسة الذاتية للكلية.docx", "template_version": "supplied-1",
        "source_edition": "2015-revised-as-stated-in-template", "kind": "institutional",
        "max_pages": 100, "font": "Times New Roman", "font_size": 12,
        "line_spacing": 1.5, "excluded_standard_codes": ["11"],
        "standard_narrative_max_pages": {"1": 5, "2": 7, "3": 5, "4": 4, "5": 4, "6": 6, "7": 5, "8": 5, "9": 5, "10": 8, "12": 5},
    },
    "institutional-review": {
        "filename": "نموذج مراجعة اعتماد مؤسسى المعدل.docx", "template_version": "supplied-1",
        "source_edition": "not-stated", "kind": "institutional",
        "excluded_standard_codes": ["11"],
    },
    "program-review": {
        "filename": "نموذج مراجعة اعتماد برامجى معدل 2022.docx", "template_version": "supplied-1",
        "source_edition": "2022-revised-as-stated-in-template", "kind": "program",
    },
    "course-specification": {"filename": "CourseSpec_Template_jinja.docx", "template_version": "existing-1", "source_edition": "not-stated"},
    "course-report": {"filename": "CourseReport_Template_jinja.docx", "template_version": "existing-1", "source_edition": "not-stated"},
    "course-specification-derived": {"filename": "backend/templates/CourseSpec_Template.docx", "template_version": "normalized-1", "source_edition": "not-stated", "derived_from": "course-specification"},
    "course-report-derived": {"filename": "backend/templates/CourseReport_Template.docx", "template_version": "normalized-1", "source_edition": "not-stated", "derived_from": "course-report"},
}
# Explicit application-derived variants retain the supplied originals while
# covering all twelve standards. They are not the restricted 2015 faculty form.
for original, derived in [('institutional-self-study','institutional-self-study-full'),('institutional-review','institutional-review-full')]:
    SOURCES[derived]={**SOURCES[original],'template_version':'full-scope-derived-1','derived_from':original,'source_edition':'application-derived full-scope layout; academic format acceptance pending','excluded_standard_codes':[]}
from backend.documents.program_sources import QUALIFICATION_SOURCES,SPECIFICATION_SOURCES
for key,filename in QUALIFICATION_SOURCES.items():
    SOURCES[key]={'filename':f'LATEST FILES/{filename}','template_version':'supplied-qualification-1','source_edition':'2025-guidance-as-stated-in-source','kind':'program','purpose':'qualification-description'}
for key,filename in SPECIFICATION_SOURCES.items():
    SOURCES[key]={'filename':filename,'template_version':'supplied-program-1','source_edition':'2025-as-stated-in-source;filename-2026','kind':'program','purpose':'program-specification'}


def source_registry():
    records = []
    for key, source in SOURCES.items():
        path = ROOT / source["filename"]
        records.append({"id": key, "name": template_display_name(key, source["filename"]), **source, "available": path.is_file(),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None})
    return records


def template_for(kind: str, framework_type: str, *, full_scope: bool = False):
    key = ("program-review" if framework_type == "program" else "institutional-review") if kind == "review" else (
        "program-review" if framework_type == "program" else "institutional-self-study")
    if full_scope and framework_type=='institutional':key+='-full'
    record = next(item for item in source_registry() if item["id"] == key)
    if not record["available"]:
        from backend.documents.errors import DocumentError
        raise DocumentError("template_unavailable", f"Required source template is unavailable: {key}")
    return record
