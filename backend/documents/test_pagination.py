from io import BytesIO
from unittest.mock import patch
from django.test import SimpleTestCase
from docx import Document
from pypdf import PdfWriter
from backend.documents.contents import add_contents,populate_contents,contents_fields
from backend.documents.pdf import render_document
from backend.documents.errors import DocumentError

class PaginationTests(SimpleTestCase):
    def source(self):
        doc=Document();doc.add_paragraph('SYNTHETIC REPORT ONLY','Title');add_contents(doc,rtl=False)
        doc.add_paragraph('Actual first section','Heading 1');doc.add_paragraph('Synthetic text');doc.add_paragraph('Actual second section','Heading 1')
        populate_contents(doc,rtl=False);out=BytesIO();doc.save(out);return out.getvalue()
    def pdf(self,names,page=1):
        writer=PdfWriter()
        for _ in range(3):writer.add_blank_page(width=595,height=842)
        for name in names:writer.add_named_destination(name,page)
        out=BytesIO();writer.write(out);return out.getvalue()
    def test_docx_cache_and_pdf_page_destinations_converge(self):
        raw=self.source();refs=contents_fields(raw);self.assertEqual(len(refs),2)
        with patch('backend.documents.pdf._convert_once',return_value=self.pdf(refs)) as convert:
            docx,pdf,details=render_document(raw);self.assertEqual(convert.call_count,2)
        self.assertTrue(pdf.startswith(b'%PDF'));self.assertTrue(details['enabled']);self.assertEqual(set(contents_fields(docx).values()),{'2'})
        self.assertEqual(details['entries'],2)
    def test_missing_destinations_stop_publication(self):
        with patch('backend.documents.pdf._convert_once',return_value=self.pdf([])):
            with self.assertRaises(DocumentError) as error:render_document(self.source())
        self.assertEqual(error.exception.code,'pagination_unavailable')
    def test_unstable_pagination_stops_publication(self):
        raw=self.source();refs=contents_fields(raw)
        with patch('backend.documents.pdf._convert_once',side_effect=[self.pdf(refs,1),self.pdf(refs,2)]*2):
            with self.assertRaises(DocumentError) as error:render_document(raw)
        self.assertEqual(error.exception.code,'pagination_unstable')
    def test_final_render_still_enforces_template_page_budget(self):
        raw=self.source()
        with patch('backend.documents.pdf._convert_once',return_value=self.pdf(contents_fields(raw))):
            with self.assertRaises(DocumentError) as error:render_document(raw,max_pages=1)
        self.assertEqual(error.exception.code,'page_limit_exceeded')
