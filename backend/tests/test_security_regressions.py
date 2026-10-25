import asyncio
import io
import json
import zipfile

from fastapi.testclient import TestClient
import backend.main as main


def workspace_with_reused_file():
    framework = main.load_qa_framework("program")
    first, second = framework["standards"][0]["indicators"][:2]
    responses = {}
    for indicator in (first, second):
        responses[indicator["id"]] = {"narrative": "Draft", "verifiedAt": "forged", "requirements": {
            indicator["requirements"][0]["id"]: {"evidenceIds": ["shared"], "notes": ""}}}
    workspace = {"faculty": "اختبار", "program": "برنامج عربي", "indicatorResponses": responses,
                 "evidence": {"shared": {"fileName": "proof.txt"}}}
    return workspace, first, second


def test_invalid_course_and_workspace_shapes_return_422():
    client = TestClient(main.app)
    assert client.post("/api/generate/course-spec", data={"payload": "[]"}).status_code == 422
    for workspace in ([], {"evidence": []}, {"indicatorResponses": {"bad": {"requirements": []}}}):
        response = client.post("/api/qa/generate", data={"workspace": json.dumps(workspace)})
        assert response.status_code == 422


def test_scoped_export_filters_metadata_and_ignores_forged_verification():
    workspace, first, second = workspace_with_reused_file()
    workspace["indicatorResponses"][second["id"]]["narrative"] = "PRIVATE OTHER INDICATOR"
    response = TestClient(main.app).post("/api/qa/generate", data={"framework_type": "program", "selection_type": "indicator", "selection_id": first["id"], "workspace": json.dumps(workspace)}, files={"evidence_shared": ("proof.txt", b"shared proof", "text/plain")})
    assert response.status_code == 200
    assert "filename*=" in response.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        raw = archive.read("00-Index/Workspace.json")
        exported = json.loads(raw)
        assert b"PRIVATE OTHER INDICATOR" not in raw
        assert list(exported["workspace"]["indicatorResponses"]) == [first["id"]]
        assert exported["workspace"]["indicatorResponses"][first["id"]]["verifiedAt"] == ""
        assert exported["approval"] == "draft-unverified"


def test_legacy_reused_upload_is_not_consumed_twice():
    workspace, _, _ = workspace_with_reused_file()
    response = TestClient(main.app).post("/api/qa/generate", data={"framework_type": "program", "selection_type": "all", "workspace": json.dumps(workspace)}, files={"evidence_shared": ("proof.txt", b"shared proof", "text/plain")})
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        files = [path for path in archive.namelist() if path.endswith("/proof.txt")]
        assert len(files) == 2
        assert all(archive.read(path) == b"shared proof" for path in files)


def test_legacy_export_rejects_missing_evidence():
    workspace, _, _ = workspace_with_reused_file()
    response = TestClient(main.app).post("/api/qa/generate", data={"framework_type": "program", "workspace": json.dumps(workspace)})
    assert response.status_code == 422


def test_static_fallback_rejects_paths_outside_dist(tmp_path, monkeypatch):
    if not hasattr(main, "spa"):
        return
    (tmp_path / "dist").mkdir()
    (tmp_path / "secret.txt").write_text("private test data")
    monkeypatch.setattr(main, "DIST_DIR", tmp_path / "dist")
    response = asyncio.run(main.spa("../secret.txt"))
    assert response.status_code == 404


def test_derived_template_packages_have_stable_zip_metadata(tmp_path):
    import hashlib
    from pathlib import Path
    from backend.generators.template_normalizer import normalize_course_spec_template
    source = Path(__file__).resolve().parents[2] / "CourseSpec_Template_jinja.docx"
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    first, second = tmp_path / "first.docx", tmp_path / "second.docx"
    normalize_course_spec_template(source, first)
    normalize_course_spec_template(source, second)
    assert first.read_bytes() == second.read_bytes()
    with zipfile.ZipFile(first) as archive:
        assert all(entry.date_time == (1980, 1, 1, 0, 0, 0) for entry in archive.infolist())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before


def test_office_relationship_external_targets_cannot_hide_behind_xml_spacing_or_entities():
    from backend.apps.evidence.services import validate_upload
    from django.core.files.uploadedfile import SimpleUploadedFile
    from rest_framework.exceptions import ValidationError
    import pytest
    import io
    import zipfile
    for relationship in [
        '<Relationship TargetMode = "External" Target="https://example.invalid/proof"/>',
        '<Relationship TargetMode="&#69;xternal" Target="secret"/>',
        '<Relationship Target="file:///private/secret"/>',
    ]:
        archive = io.BytesIO()
        with zipfile.ZipFile(archive,'w') as handle:
            handle.writestr('word/document.xml','<document/>')
            handle.writestr('word/_rels/document.xml.rels',f'<Relationships>{relationship}</Relationships>')
        with pytest.raises(ValidationError):
            validate_upload(SimpleUploadedFile('unsafe.docx',archive.getvalue()))
