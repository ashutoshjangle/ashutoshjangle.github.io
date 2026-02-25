"""PDF text extraction, rendering, and chunking utilities."""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import fitz  # PyMuPDF


@dataclass
class PageText:
    """Extracted text and metadata for a single PDF page."""
    page_number: int
    text: str


@dataclass
class PDFDocument:
    """Represents a loaded PDF document with extracted text."""
    path: str
    pages: List[PageText] = field(default_factory=list)
    total_pages: int = 0

    @property
    def full_text(self) -> str:
        """Return the full concatenated text of all pages."""
        return "\n\n".join(
            f"[Page {p.page_number + 1}]\n{p.text}" for p in self.pages
        )

    @property
    def has_text(self) -> bool:
        """Check if the PDF has any extractable text."""
        return any(p.text.strip() for p in self.pages)


def extract_text(pdf_path: str) -> PDFDocument:
    """Extract text from all pages of a PDF.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        A PDFDocument containing extracted text per page.

    Raises:
        FileNotFoundError: If the PDF file does not exist.
        fitz.FileDataError: If the file is not a valid PDF.
    """
    doc = fitz.open(pdf_path)
    pages: List[PageText] = []
    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text("text")
        pages.append(PageText(page_number=i, text=text))
    pdf_doc = PDFDocument(path=pdf_path, pages=pages, total_pages=len(doc))
    doc.close()
    return pdf_doc


def chunk_text(
    pdf_doc: PDFDocument,
    selected_page: int,
    max_chars: int = 80000,
) -> str:
    """Build a context string that fits within token limits.

    Prioritizes pages around the selection and includes a summary of
    distant pages if the full text exceeds ``max_chars``.

    Args:
        pdf_doc: The loaded PDF document.
        selected_page: The page index where text was selected.
        max_chars: Maximum character count for the context.

    Returns:
        A context string suitable for sending to the LLM.
    """
    full = pdf_doc.full_text
    if len(full) <= max_chars:
        return full

    # Prioritise nearby pages
    radius = 3
    nearby_pages = [
        p for p in pdf_doc.pages
        if abs(p.page_number - selected_page) <= radius
    ]
    nearby_text = "\n\n".join(
        f"[Page {p.page_number + 1}]\n{p.text}" for p in nearby_pages
    )

    # Summarise the rest
    other_pages = [
        p for p in pdf_doc.pages
        if abs(p.page_number - selected_page) > radius
    ]
    summary_parts: List[str] = []
    for p in other_pages:
        snippet = p.text[:200].replace("\n", " ").strip()
        if snippet:
            summary_parts.append(f"Page {p.page_number + 1}: {snippet}...")

    summary = "\n".join(summary_parts)
    remaining = max_chars - len(nearby_text) - 200
    if remaining > 0:
        summary = summary[:remaining]

    return (
        f"=== Nearby pages (around page {selected_page + 1}) ===\n"
        f"{nearby_text}\n\n"
        f"=== Summary of other pages ===\n{summary}"
    )


def render_page(pdf_path: str, page_num: int, zoom: float = 2.0) -> bytes:
    """Render a single PDF page as PNG bytes.

    Args:
        pdf_path: Path to the PDF file.
        page_num: Zero-based page index.
        zoom: Zoom factor for rendering (default 2.0 for high DPI).

    Returns:
        PNG image data as bytes.
    """
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    png_data = pix.tobytes("png")
    doc.close()
    return png_data


def search_text_rects(
    pdf_path: str,
    page_num: int,
    search_text: str,
) -> List[Tuple[float, float, float, float]]:
    """Find bounding rectangles for text on a PDF page.

    Args:
        pdf_path: Path to the PDF file.
        page_num: Zero-based page index.
        search_text: Text to search for on the page.

    Returns:
        List of (x0, y0, x1, y1) rectangles in PDF coordinates.
    """
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    rects = page.search_for(search_text)
    result = [(r.x0, r.y0, r.x1, r.y1) for r in rects]
    doc.close()
    return result
