"""Bounded PDF conversion in a disposable profile and working directory."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile

from backend.documents.errors import DocumentError


def validate_pdf(data: bytes, *, max_pages=None, standard_limits=None):
    try:
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(data))
        pages = len(reader.pages)
        if max_pages and pages > max_pages:
            raise DocumentError("page_limit_exceeded", f"Rendered document has {pages} pages; template maximum is {max_pages}.")
        for code, limit in (standard_limits or {}).items():
            destinations = reader.named_destinations
            def marker(boundary):
                name = f"galala_narrative_{code}_{boundary}"
                # Writer 25.2 exports OOXML bookmark underscores as literal 5F
                # and a PDF Name key; pypdf exposes that key with a leading /.
                encoded = name.replace('_', '5F')
                return destinations.get(name) or destinations.get('/' + encoded) or destinations.get(encoded)
            start, end = marker('start'), marker('end')
            if start is None or end is None:
                raise DocumentError("page_budget_validation_unavailable", f"The PDF converter did not preserve the narrative boundaries for standard {code}.")
            span = reader.get_destination_page_number(end) - reader.get_destination_page_number(start) + 1
            if span < 1 or span > int(limit):
                raise DocumentError("standard_page_limit_exceeded", f"Standard {code} narrative spans {span} pages; its template maximum is {limit}.")
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("pdf_validation_failed", "The rendered PDF could not be validated.") from exc


def _convert_once(content: bytes, *, max_pages: int | None = None, standard_limits=None) -> bytes:
    executable = os.environ.get("LIBREOFFICE_BINARY") or shutil.which("libreoffice") or shutil.which("soffice")
    if not executable:
        raise DocumentError("pdf_converter_unavailable", "PDF conversion requires the document worker with LibreOffice installed.")
    with tempfile.TemporaryDirectory(prefix="galala-convert-") as directory:
        root = Path(directory)
        source = root / "study.docx"
        source.write_bytes(content)
        pdf_filter = 'pdf:writer_pdf_Export:{"ExportBookmarks":{"type":"boolean","value":"true"},"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"}}'
        command = [executable, f"-env:UserInstallation={(root / 'profile').as_uri()}", "--headless", "--nologo", "--nodefault", "--nofirststartwizard", "--convert-to", pdf_filter, "--outdir", str(root), str(source)]
        try:
            process = subprocess.Popen(command, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, start_new_session=True)
            try:
                process.communicate(timeout=int(os.environ.get("PDF_CONVERSION_TIMEOUT", "90")))
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.communicate()
                raise
        except subprocess.TimeoutExpired as exc:
            raise DocumentError("pdf_conversion_timeout", "PDF conversion exceeded its time limit.") from exc
        except OSError as exc:
            raise DocumentError("pdf_converter_unavailable", "The configured PDF converter could not start.") from exc
        output = root / "study.pdf"
        if process.returncode or not output.is_file() or output.stat().st_size == 0:
            raise DocumentError("pdf_conversion_failed", "The document worker could not convert this document.")
        if output.stat().st_size > 100 * 1024 * 1024:
            raise DocumentError("artifact_too_large", "The rendered PDF exceeds the output size limit.")
        data = output.read_bytes()
    return data


def render_document(content:bytes,*,max_pages=None,standard_limits=None):
    """Resolve contents against actual rendered pages; fail closed if they do not stabilize."""
    from backend.documents.contents import contents_fields,cache_contents_pages,rendered_contents_pages
    refs=contents_fields(content)
    if not refs:
        pdf=_convert_once(content);validate_pdf(pdf,max_pages=max_pages,standard_limits=standard_limits)
        return content,pdf,{'enabled':False}
    for attempt in range(1,5):
        pdf=_convert_once(content);pages,count=rendered_contents_pages(pdf,refs)
        if pages==refs:
            validate_pdf(pdf,max_pages=max_pages,standard_limits=standard_limits)
            return content,pdf,{'enabled':True,'method':'rendered-bookmarks-and-Word-PAGEREF','entries':len(refs),'pages':count,'passes':attempt}
        content=cache_contents_pages(content,pages);refs=pages
    raise DocumentError('pagination_unstable','Report pagination did not stabilize. Publication was stopped.')


def convert_to_pdf(content:bytes,*,max_pages=None,standard_limits=None)->bytes:
    return render_document(content,max_pages=max_pages,standard_limits=standard_limits)[1]
