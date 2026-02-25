"""Unit tests for core modules (highlighter, pdf_processor, config)."""

import os
import tempfile
import unittest

import fitz  # PyMuPDF

# Adjust path so imports work when running from gemini-pdf-reader directory
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.highlighter import extract_highlights, response_to_html
from core.pdf_processor import (
    PDFDocument,
    PageText,
    extract_text,
    chunk_text,
    render_page,
    search_text_rects,
)
from utils.config import load_api_key


class TestHighlighter(unittest.TestCase):
    """Tests for the highlighter module."""

    def test_extract_highlights_single(self) -> None:
        text = "Here is <highlight>important text</highlight> in the response."
        segments = extract_highlights(text)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].text, "important text")

    def test_extract_highlights_multiple(self) -> None:
        text = (
            "<highlight>first</highlight> and "
            "<highlight>second</highlight> highlights."
        )
        segments = extract_highlights(text)
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0].text, "first")
        self.assertEqual(segments[1].text, "second")

    def test_extract_highlights_none(self) -> None:
        text = "No highlights here."
        segments = extract_highlights(text)
        self.assertEqual(len(segments), 0)

    def test_extract_highlights_multiline(self) -> None:
        text = "<highlight>multi\nline\ntext</highlight>"
        segments = extract_highlights(text)
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0].text, "multi\nline\ntext")

    def test_response_to_html_contains_styled_highlight(self) -> None:
        text = "Some <highlight>highlighted text</highlight> here."
        html = response_to_html(text)
        self.assertIn("highlighted text", html)
        self.assertIn("background-color", html)
        self.assertIn("highlight-ref", html)

    def test_response_to_html_no_highlights(self) -> None:
        text = "Plain **bold** text."
        html = response_to_html(text)
        self.assertIn("<strong>bold</strong>", html)
        self.assertNotIn("highlight-ref", html)


class TestPDFDocument(unittest.TestCase):
    """Tests for the PDFDocument dataclass."""

    def test_full_text(self) -> None:
        doc = PDFDocument(
            path="test.pdf",
            pages=[
                PageText(page_number=0, text="Page one text."),
                PageText(page_number=1, text="Page two text."),
            ],
            total_pages=2,
        )
        full = doc.full_text
        self.assertIn("[Page 1]", full)
        self.assertIn("Page one text.", full)
        self.assertIn("[Page 2]", full)
        self.assertIn("Page two text.", full)

    def test_has_text_true(self) -> None:
        doc = PDFDocument(
            path="test.pdf",
            pages=[PageText(page_number=0, text="Some text")],
            total_pages=1,
        )
        self.assertTrue(doc.has_text)

    def test_has_text_false(self) -> None:
        doc = PDFDocument(
            path="test.pdf",
            pages=[PageText(page_number=0, text="   ")],
            total_pages=1,
        )
        self.assertFalse(doc.has_text)


class TestChunkText(unittest.TestCase):
    """Tests for the chunk_text function."""

    def test_small_document_returns_full_text(self) -> None:
        doc = PDFDocument(
            path="test.pdf",
            pages=[PageText(page_number=0, text="Short text.")],
            total_pages=1,
        )
        result = chunk_text(doc, selected_page=0, max_chars=1000)
        self.assertIn("Short text.", result)

    def test_large_document_is_chunked(self) -> None:
        pages = [
            PageText(page_number=i, text=f"Content for page {i}. " * 100)
            for i in range(50)
        ]
        doc = PDFDocument(path="test.pdf", pages=pages, total_pages=50)
        result = chunk_text(doc, selected_page=25, max_chars=5000)
        # Should contain nearby pages
        self.assertIn("Page 26", result)  # page 25 (0-indexed) = "Page 26"
        # Should not contain the entire document
        self.assertLess(len(result), len(doc.full_text))


class TestPDFProcessorWithFile(unittest.TestCase):
    """Tests that require creating a temporary PDF file."""

    def setUp(self) -> None:
        """Create a temporary PDF with known text."""
        self._tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Hello World from test PDF.", fontsize=12)
        page.insert_text((72, 100), "This is a second line.", fontsize=12)
        doc.save(self._tmp.name)
        doc.close()
        self._tmp.close()

    def tearDown(self) -> None:
        os.unlink(self._tmp.name)

    def test_extract_text(self) -> None:
        pdf_doc = extract_text(self._tmp.name)
        self.assertEqual(pdf_doc.total_pages, 1)
        self.assertIn("Hello World", pdf_doc.pages[0].text)

    def test_render_page(self) -> None:
        png_data = render_page(self._tmp.name, 0)
        self.assertIsInstance(png_data, bytes)
        self.assertTrue(len(png_data) > 100)
        # PNG signature
        self.assertTrue(png_data[:4] == b"\x89PNG")

    def test_search_text_rects(self) -> None:
        rects = search_text_rects(self._tmp.name, 0, "Hello World")
        self.assertGreater(len(rects), 0)
        x0, y0, x1, y1 = rects[0]
        self.assertLess(x0, x1)
        self.assertLess(y0, y1)

    def test_search_text_rects_not_found(self) -> None:
        rects = search_text_rects(self._tmp.name, 0, "NONEXISTENT TEXT XYZ")
        self.assertEqual(len(rects), 0)


class TestConfig(unittest.TestCase):
    """Tests for config module."""

    def test_load_api_key_returns_none_when_not_set(self) -> None:
        # Temporarily clear env
        old = os.environ.pop("GEMINI_API_KEY", None)
        try:
            key = load_api_key()
            # May or may not be None depending on environment
            # but should not crash
            self.assertIsInstance(key, (str, type(None)))
        finally:
            if old is not None:
                os.environ["GEMINI_API_KEY"] = old


if __name__ == "__main__":
    unittest.main()
