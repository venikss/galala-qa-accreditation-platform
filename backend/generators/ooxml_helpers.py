from __future__ import annotations

import io

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

LANDSCAPE_LOGO_WIDTH = Inches(3.1)
HEADER_LOGO_WIDTH = Inches(2.0)


def add_export_notice(document, data):
    """Make approval/provenance visible in exported documents, not just the ZIP."""
    context = getattr(data, 'export_context', None)
    if not context:
        return
    anchor = document.add_paragraph('')
    document._element.body.remove(anchor._p)
    document._element.body.insert(0, anchor._p)
    status = 'APPROVED SNAPSHOT' if context.get('approved') else 'DRAFT - NOT AN APPROVED COURSE FILE'
    run = anchor.add_run(f"{status} | Revision: {context.get('revision')} | Snapshot: {context.get('snapshot')}")
    run.bold = True
    run.font.size = Pt(9)


def new_landscape_document(logo_bytes: bytes, title: str, subtitle: str) -> Document:
    document = Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)
    section.left_margin = Inches(0.6)
    section.right_margin = Inches(0.6)

    if logo_bytes:
        picture = io.BytesIO(logo_bytes)
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.add_run().add_picture(picture, width=LANDSCAPE_LOGO_WIDTH)

    title_paragraph = document.add_paragraph()
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_paragraph.add_run(title)
    title_run.bold = True
    title_run.font.size = Pt(14)
    title_run.font.name = "Cambria"

    subtitle_paragraph = document.add_paragraph()
    subtitle_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle_paragraph.add_run(subtitle)
    subtitle_run.italic = True
    subtitle_run.font.size = Pt(10)
    subtitle_run.font.name = "Times New Roman"

    return document


def clear_story(part) -> None:
    element = part._element
    for child in list(element):
        element.remove(child)
    part.add_paragraph("")


def remove_paragraph(paragraph) -> None:
    element = paragraph._element
    parent = element.getparent()
    if parent is not None:
        parent.remove(element)
    paragraph._p = paragraph._element = None


def remove_table(table) -> None:
    element = table._element
    parent = element.getparent()
    if parent is not None:
        parent.remove(element)
    table._element = table._tbl = None


def trim_leading_empty_paragraphs(document: Document) -> None:
    body = document._element.body
    while len(body):
        first = body[0]
        if first.tag != qn('w:p') or first.xpath('.//w:t | .//w:drawing | .//w:pict | .//w:object | .//w:sectPr'):
            break
        body.remove(first)


def insert_simple_document_header(
    document: Document,
    *,
    logo_bytes: bytes,
    title: str,
    metadata_lines: list[str],
) -> None:
    trim_leading_empty_paragraphs(document)
    # Some source templates begin with a table. Insert before the actual first
    # body element, not merely before the first paragraph (which may follow it).
    anchor = document.add_paragraph("")
    document._element.body.remove(anchor._p)
    document._element.body.insert(0, anchor._p)

    if logo_bytes:
        logo_paragraph = anchor.insert_paragraph_before()
        logo_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        logo_paragraph.paragraph_format.space_after = Pt(6)
        logo_paragraph.add_run().add_picture(io.BytesIO(logo_bytes), width=HEADER_LOGO_WIDTH)

    title_paragraph = anchor.insert_paragraph_before()
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_paragraph.paragraph_format.space_after = Pt(4)
    title_run = title_paragraph.add_run(title)
    title_run.bold = True
    title_run.font.size = Pt(18)
    title_run.font.name = "Cambria"

    for line in metadata_lines:
        if not line.strip():
            continue
        paragraph = anchor.insert_paragraph_before()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(6)
        run = paragraph.add_run(line)
        run.font.name = "Times New Roman"
        run.font.size = Pt(11)


def simplify_template_document(
    document: Document,
    *,
    logo_bytes: bytes,
    title: str,
    metadata_lines: list[str],
) -> None:
    # Source templates contain an absolutely positioned schedule table. Once
    # dynamic rows extend across pages, floating positioning lets later sections
    # overlap it. Generated copies use normal document flow; originals stay intact.
    # Remove source-document title/year text boxes from generated copies; they
    # otherwise float over new tables and repeat the old document identity.
    for alternate in list(document._element.xpath(".//*[local-name()='AlternateContent']")):
        if alternate.xpath(".//*[local-name()='anchor' and namespace-uri()='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing']"):
            # Remove both modern drawing and legacy VML fallback of this source
            # decoration; leaving the fallback can reserve a spurious final page.
            alternate.getparent().remove(alternate)
    for anchor in list(document._element.xpath(".//wp:anchor")):
        anchor.getparent().remove(anchor)
    for positioning in list(document._element.xpath(".//w:tblpPr")):
        positioning.getparent().remove(positioning)
    for section in document.sections:
        clear_story(section.header)
        if section.different_first_page_header_footer:
            clear_story(section.first_page_header)
        section.different_first_page_header_footer = False
        section.top_margin = Inches(0.75)
        section.header_distance = Inches(0.25)
    basic = next((p for p in document.paragraphs if p.text.replace("\t", "").strip().lower() == "basic information"), None)
    if basic is not None and document.tables:
        document.tables[0]._tbl.addprevious(basic._p)
    insert_simple_document_header(
        document,
        logo_bytes=logo_bytes,
        title=title,
        metadata_lines=metadata_lines,
    )
    # Trim only the empty tail. Empty paragraphs between tables are structural
    # separators in Word and must remain, otherwise neighboring tables merge.
    body = document._element.body
    for element in reversed(list(body)):
        if element.tag == qn('w:sectPr'):
            continue
        if element.tag != qn('w:p') or element.xpath('.//w:t | .//w:drawing | .//w:pict | .//w:object | .//w:sectPr'):
            break
        body.remove(element)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_run_font_name(run, font_name: str) -> None:
    run.font.name = font_name
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        r_fonts.set(qn(f"w:{attr}"), font_name)


def set_cell_text(
    cell,
    text: str,
    *,
    bold: bool = False,
    align: str = "center",
    font_size: int = 8,
    shading: str | None = None,
    font_name: str = "Times New Roman",
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
    }.get(align, WD_ALIGN_PARAGRAPH.CENTER)
    run = paragraph.add_run(text)
    run.bold = bold
    set_run_font_name(run, font_name)
    run.font.size = Pt(font_size)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if shading:
        shade_cell(cell, shading)


def repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_table_fixed_layout(table) -> None:
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")


def set_column_width(table, column_index: int, width) -> None:
    width_twips = str(int(width.twips))
    for cell in table.columns[column_index].cells:
        cell.width = width
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_w = tc_pr.find(qn("w:tcW"))
        if tc_w is None:
            tc_w = OxmlElement("w:tcW")
            tc_pr.append(tc_w)
        tc_w.set(qn("w:w"), width_twips)
        tc_w.set(qn("w:type"), "dxa")


def merge_vertical_cells(
    table,
    column_index: int,
    start_row: int,
    end_row: int,
    *,
    text: str = "",
    bold: bool = False,
    align: str = "left",
    font_size: int = 8,
    shading: str | None = None,
    font_name: str = "Times New Roman",
):
    if end_row <= start_row:
        set_cell_text(
            table.cell(start_row, column_index),
            text,
            bold=bold,
            align=align,
            font_size=font_size,
            shading=shading,
            font_name=font_name,
        )
        return table.cell(start_row, column_index)

    merged = table.cell(start_row, column_index)
    for row_index in range(start_row + 1, end_row + 1):
        merged = merged.merge(table.cell(row_index, column_index))
    set_cell_text(
        merged,
        text,
        bold=bold,
        align=align,
        font_size=font_size,
        shading=shading,
        font_name=font_name,
    )
    return merged


def add_signature_lines(document: Document, labels: list[str]) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(10)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.keep_together = True
    for index, label in enumerate(labels):
        run = paragraph.add_run(f"{label}: ______________________________")
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        if index < len(labels) - 1:
            run.add_break()


def save_document(document: Document) -> bytes:
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
