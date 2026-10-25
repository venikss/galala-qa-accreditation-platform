"""Authenticated compatibility for the existing course forms during migration.

These outputs are drafts from user-supplied input. Persistent study exports use the
publishing job API and immutable snapshots instead.
"""
import io
import json
import warnings
import zipfile
from types import SimpleNamespace

from django.core.files.base import ContentFile
from django.http import FileResponse
from fastapi import HTTPException
from PIL import Image
from pydantic import ValidationError as ModelValidationError
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from backend.generators import assessment_matrix, blueprint_written, course_matrix, course_report, course_spec, teaching_matrix
from backend.generators.common import DEFAULT_LOGO_PATH, doc_name, enforce_valid, make_zip_filename
from backend.models.course_data import FullCourseData

GENERATORS = {
    'course-spec': (course_spec, ''), 'course-report': (course_report, ' - CourseReport'),
    'course-matrix': (course_matrix, ' - Matrix'), 'teaching-matrix': (teaching_matrix, ' - Teaching Matrix'),
    'assessment-matrix': (assessment_matrix, ' - Assessment Matrix'),
    'blueprint-written': (blueprint_written, ' - Blueprint Written'),
}

class GenerationThrottle(UserRateThrottle):
    rate = '10/min'
    scope = 'course-generation'

def validated_logo(upload):
    if upload is None:
        if not DEFAULT_LOGO_PATH.exists():
            raise ValidationError({'logo': 'Default logo is unavailable; prepare application assets.'})
        return DEFAULT_LOGO_PATH.read_bytes()
    if upload.size > 2 * 1024 * 1024:
        raise ValidationError({'logo': 'Logo must be at most 2 MB.'})
    raw = upload.read()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as image:
                if image.format not in ('PNG', 'JPEG', 'WEBP') or image.width * image.height > 16_000_000:
                    raise ValueError('Unsupported image or pixel dimensions')
                image.verify()
            with Image.open(io.BytesIO(raw)) as image:
                output = io.BytesIO()
                image.convert('RGB').save(output, format='JPEG', quality=90)
                return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValidationError({'logo': 'Upload a valid PNG, JPEG or WebP logo within the pixel limit.'})

def scanned_support(upload):
    from backend.apps.evidence.services import validate_upload, scan_version
    name, _ = validate_upload(upload)
    upload.seek(0)
    raw = upload.read(25 * 1024 * 1024 + 1)
    if len(raw) > 25 * 1024 * 1024:
        raise ValidationError({'files': 'Supporting file exceeds the upload limit.'})
    class Probe(SimpleNamespace):
        def save(self, **kwargs):
            pass
    probe = Probe(file=ContentFile(raw), scan_status='pending', scan_detail='')
    scan_version(probe)
    if probe.scan_status != 'accepted':
        raise ValidationError({'files': f'{name}: scanner did not accept this file. {probe.scan_detail}'})
    return name, raw

class LegacyCourseGenerateView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [GenerationThrottle]

    def post(self, request, kind):
        if kind not in GENERATORS and kind != 'all':
            return Response({'detail': 'Unknown document type.'}, status=404)
        payload = request.data.get('payload')
        if not isinstance(payload, str) or len(payload.encode('utf-8')) > 2 * 1024 * 1024:
            raise ValidationError({'payload': 'Supply course JSON within the 2 MB limit.'})
        try:
            data = FullCourseData.model_validate_json(payload)
            data = enforce_valid(data, document_key=kind)
            data.export_context = {'approved': False, 'revision': 'local draft', 'snapshot': 'unsubmitted'}
            logo = validated_logo(request.FILES.get('logo'))
            if kind != 'all':
                generator, suffix = GENERATORS[kind]
                content = generator.generate(data, logo)
                return FileResponse(io.BytesIO(content), as_attachment=True, filename=doc_name(data, suffix),
                    content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            # Preserve the numbered legacy package and validate all supplementary bytes.
            from backend.main import PACKAGE_FOLDER_NAMES, SUPPORTING_UPLOAD_FIELDS, unique_zip_path, zip_directory_entry
            output = io.BytesIO(); used = set(); total = 0; count = 0
            folders = {'course-spec': 'course_spec', 'course-report': 'course_report',
                'course-matrix': 'matrices', 'teaching-matrix': 'matrices',
                'assessment-matrix': 'matrices', 'blueprint-written': 'blueprint_written'}
            with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
                for folder in PACKAGE_FOLDER_NAMES.values(): zip_directory_entry(archive, folder)
                for key, (generator, suffix) in GENERATORS.items():
                    archive.writestr(unique_zip_path(used, PACKAGE_FOLDER_NAMES[folders[key]], doc_name(data, suffix)),
                        generator.generate(data, logo))
                if data.timetable:
                    from backend.generators.semester_schedule import generate
                    archive.writestr(unique_zip_path(used, PACKAGE_FOLDER_NAMES['semester_schedule'], doc_name(data, ' - Semester Schedule')), generate(data, logo))
                for field, folder in SUPPORTING_UPLOAD_FIELDS.items():
                    for upload in request.FILES.getlist(field):
                        count += 1; total += upload.size
                        if count > 100 or total > 25 * 1024 * 1024:
                            raise ValidationError({'files': 'A draft package supports at most 100 files and 25 MB of uploads.'})
                        name, raw = scanned_support(upload)
                        archive.writestr(unique_zip_path(used, folder, name), raw)
                archive.writestr('DRAFT.txt', 'Draft course package generated from supplied data; not an approved study snapshot.\n')
            output.seek(0)
            return FileResponse(output, as_attachment=True, filename=make_zip_filename(data), content_type='application/zip')
        except ModelValidationError as exc:
            return Response({'detail': {'errors': ['Invalid course input.'], 'fields': exc.errors(include_input=False, include_context=False)}}, status=422)
        except HTTPException as exc:
            return Response({'detail': exc.detail}, status=exc.status_code)
