from __future__ import annotations

import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape


def fill_template(template_path: str | Path, mapping: dict[str, str]) -> bytes:
    source = Path(template_path)
    escaped_mapping = {key: escape(str(value or "")) for key, value in mapping.items()}
    output = io.BytesIO()
    with zipfile.ZipFile(source, "r") as read_zip, zipfile.ZipFile(
        output, "w", zipfile.ZIP_DEFLATED
    ) as write_zip:
        for info in read_zip.infolist():
            content = read_zip.read(info.filename)
            if info.filename.endswith(".xml"):
                text = content.decode("utf-8")
                for key, value in escaped_mapping.items():
                    text = text.replace("{{" + key + "}}", value or "")
                content = text.encode("utf-8")
            write_zip.writestr(info, content)
    return output.getvalue()
