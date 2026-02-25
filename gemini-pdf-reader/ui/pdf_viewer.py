"""PDF rendering widget with text selection and highlighting."""

from typing import List, Optional, Tuple

from PyQt6.QtCore import Qt, QPoint, QRect, pyqtSignal
from PyQt6.QtGui import (
    QImage,
    QPixmap,
    QPainter,
    QColor,
    QMouseEvent,
    QAction,
    QKeySequence,
)
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QPushButton,
    QSpinBox,
    QMenu,
)

from core import pdf_processor


class PDFPageLabel(QLabel):
    """Label widget that displays a rendered PDF page and supports selection."""

    text_selected = pyqtSignal(str)  # Emitted with selected text
    explain_requested = pyqtSignal(str)
    summarize_requested = pyqtSignal(str)
    define_requested = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._selection_start: Optional[QPoint] = None
        self._selection_end: Optional[QPoint] = None
        self._selecting = False
        self._highlight_rects: List[Tuple[float, float, float, float]] = []
        self._zoom = 2.0
        self._base_pixmap: Optional[QPixmap] = None

    def set_page_image(self, png_data: bytes, zoom: float = 2.0) -> None:
        """Load a page image from PNG data.

        Args:
            png_data: PNG image bytes.
            zoom: The zoom factor used to render the page.
        """
        self._zoom = zoom
        image = QImage.fromData(png_data)
        self._base_pixmap = QPixmap.fromImage(image)
        self._highlight_rects = []
        self._selection_start = None
        self._selection_end = None
        self._repaint()

    def set_highlight_rects(
        self, rects: List[Tuple[float, float, float, float]]
    ) -> None:
        """Set rectangles to highlight on the page.

        Args:
            rects: List of (x0, y0, x1, y1) in PDF coordinates.
        """
        self._highlight_rects = rects
        self._repaint()

    def clear_highlights(self) -> None:
        """Remove all highlight overlays."""
        self._highlight_rects = []
        self._repaint()

    def _repaint(self) -> None:
        """Redraw the page with highlights and selection overlay."""
        if self._base_pixmap is None:
            return

        pixmap = self._base_pixmap.copy()
        painter = QPainter(pixmap)

        # Draw highlight rectangles (from Gemini references)
        highlight_color = QColor(255, 235, 59, 80)  # Semi-transparent yellow
        painter.setBrush(highlight_color)
        painter.setPen(Qt.PenStyle.NoPen)
        for x0, y0, x1, y1 in self._highlight_rects:
            rect = QRect(
                int(x0 * self._zoom),
                int(y0 * self._zoom),
                int((x1 - x0) * self._zoom),
                int((y1 - y0) * self._zoom),
            )
            painter.drawRect(rect)

        # Draw selection rectangle
        if self._selection_start and self._selection_end:
            sel_color = QColor(66, 133, 244, 60)  # Semi-transparent blue
            painter.setBrush(sel_color)
            painter.setPen(QColor(66, 133, 244, 150))
            rect = QRect(self._selection_start, self._selection_end).normalized()
            painter.drawRect(rect)

        painter.end()
        self.setPixmap(pixmap)

    # --- Mouse events for text selection ---

    def mousePressEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        """Start selection on left click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._selecting = True
            self._selection_start = event.pos()
            self._selection_end = event.pos()
            self._repaint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        """Update selection rectangle while dragging."""
        if self._selecting:
            self._selection_end = event.pos()
            self._repaint()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        """Finish selection and extract text."""
        if event.button() == Qt.MouseButton.LeftButton and self._selecting:
            self._selecting = False
            self._selection_end = event.pos()
            self._repaint()

    def contextMenuEvent(self, event):  # type: ignore[override]
        """Show context menu with Gemini actions."""
        selected = self._get_selected_text()
        if not selected:
            return

        menu = QMenu(self)
        explain_action = QAction("Explain with Gemini", self)
        explain_action.setShortcut(QKeySequence("Ctrl+E"))
        explain_action.triggered.connect(lambda: self.explain_requested.emit(selected))

        summarize_action = QAction("Summarize Selection", self)
        summarize_action.triggered.connect(
            lambda: self.summarize_requested.emit(selected)
        )

        define_action = QAction("Define Term", self)
        define_action.triggered.connect(lambda: self.define_requested.emit(selected))

        menu.addAction(explain_action)
        menu.addAction(summarize_action)
        menu.addAction(define_action)
        menu.exec(event.globalPos())

    def _get_selected_text(self) -> str:
        """Retrieve text within the selection rectangle from the parent viewer."""
        parent = self.parent()
        while parent and not isinstance(parent, PDFViewer):
            parent = parent.parent()
        if parent and isinstance(parent, PDFViewer):
            return parent.get_selected_text(
                self._selection_start, self._selection_end
            )
        return ""


class PDFViewer(QWidget):
    """PDF viewer widget with page navigation, zoom, and text selection."""

    explain_requested = pyqtSignal(str)
    summarize_requested = pyqtSignal(str)
    define_requested = pyqtSignal(str)
    page_changed = pyqtSignal(int)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._pdf_path: Optional[str] = None
        self._total_pages = 0
        self._current_page = 0
        self._zoom = 2.0
        self._pdf_doc: Optional[pdf_processor.PDFDocument] = None

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the viewer layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Page display area
        self._scroll_area = QScrollArea()
        self._page_label = PDFPageLabel()
        self._page_label.explain_requested.connect(self.explain_requested)
        self._page_label.summarize_requested.connect(self.summarize_requested)
        self._page_label.define_requested.connect(self.define_requested)
        self._scroll_area.setWidget(self._page_label)
        self._scroll_area.setWidgetResizable(False)
        layout.addWidget(self._scroll_area)

        # Navigation bar
        nav_layout = QHBoxLayout()
        self._prev_btn = QPushButton("<")
        self._prev_btn.setFixedWidth(30)
        self._prev_btn.clicked.connect(self._prev_page)

        self._page_spin = QSpinBox()
        self._page_spin.setMinimum(1)
        self._page_spin.setPrefix("Page: ")
        self._page_spin.valueChanged.connect(self._on_page_spin_changed)

        self._page_count_label = QLabel("of 0")

        self._next_btn = QPushButton(">")
        self._next_btn.setFixedWidth(30)
        self._next_btn.clicked.connect(self._next_page)

        self._zoom_in_btn = QPushButton("+")
        self._zoom_in_btn.setFixedWidth(30)
        self._zoom_in_btn.clicked.connect(self._zoom_in)

        self._zoom_out_btn = QPushButton("−")
        self._zoom_out_btn.setFixedWidth(30)
        self._zoom_out_btn.clicked.connect(self._zoom_out)

        self._zoom_label = QLabel("100%")

        nav_layout.addWidget(self._prev_btn)
        nav_layout.addWidget(self._page_spin)
        nav_layout.addWidget(self._page_count_label)
        nav_layout.addWidget(self._next_btn)
        nav_layout.addStretch()
        nav_layout.addWidget(self._zoom_out_btn)
        nav_layout.addWidget(self._zoom_label)
        nav_layout.addWidget(self._zoom_in_btn)

        layout.addLayout(nav_layout)

    def load_pdf(self, pdf_path: str) -> pdf_processor.PDFDocument:
        """Load and display a PDF file.

        Args:
            pdf_path: Path to the PDF file.

        Returns:
            The extracted PDFDocument.

        Raises:
            Exception: On load failure.
        """
        self._pdf_path = pdf_path
        self._pdf_doc = pdf_processor.extract_text(pdf_path)
        self._total_pages = self._pdf_doc.total_pages
        self._current_page = 0
        self._page_spin.setMaximum(self._total_pages)
        self._page_spin.setValue(1)
        self._page_count_label.setText(f"of {self._total_pages}")
        self._render_current_page()
        return self._pdf_doc

    def _render_current_page(self) -> None:
        """Render and display the current page."""
        if not self._pdf_path:
            return
        png_data = pdf_processor.render_page(
            self._pdf_path, self._current_page, self._zoom
        )
        self._page_label.set_page_image(png_data, self._zoom)

    def get_selected_text(
        self,
        start: Optional[QPoint],
        end: Optional[QPoint],
    ) -> str:
        """Extract text within the selection rectangle.

        Maps pixel coordinates back to PDF coordinates and extracts text.

        Args:
            start: Selection start point in widget coordinates.
            end: Selection end point in widget coordinates.

        Returns:
            The selected text string, or empty string if no selection.
        """
        if not start or not end or not self._pdf_path:
            return ""

        import fitz

        doc = fitz.open(self._pdf_path)
        page = doc[self._current_page]

        # Convert widget coordinates to PDF coordinates
        rect = QRect(start, end).normalized()
        pdf_rect = fitz.Rect(
            rect.x() / self._zoom,
            rect.y() / self._zoom,
            (rect.x() + rect.width()) / self._zoom,
            (rect.y() + rect.height()) / self._zoom,
        )
        text = page.get_text("text", clip=pdf_rect).strip()
        doc.close()
        return text

    def highlight_text_on_page(
        self, page_num: int, text: str
    ) -> None:
        """Highlight matching text on a specific page.

        Args:
            page_num: Zero-based page index.
            text: Text to highlight.
        """
        if not self._pdf_path:
            return

        if page_num != self._current_page:
            self.go_to_page(page_num)

        rects = pdf_processor.search_text_rects(self._pdf_path, page_num, text)
        if rects:
            self._page_label.set_highlight_rects(rects)

    def highlight_references(self, highlights: list) -> None:
        """Highlight all Gemini references on the current page.

        Args:
            highlights: List of HighlightSegment objects.
        """
        if not self._pdf_path:
            return

        all_rects: List[Tuple[float, float, float, float]] = []
        for seg in highlights:
            rects = pdf_processor.search_text_rects(
                self._pdf_path, self._current_page, seg.text
            )
            all_rects.extend(rects)
        self._page_label.set_highlight_rects(all_rects)

    def go_to_page(self, page_num: int) -> None:
        """Navigate to a specific page.

        Args:
            page_num: Zero-based page index.
        """
        if 0 <= page_num < self._total_pages:
            self._current_page = page_num
            self._page_spin.blockSignals(True)
            self._page_spin.setValue(page_num + 1)
            self._page_spin.blockSignals(False)
            self._render_current_page()
            self.page_changed.emit(page_num)

    def scroll_to_highlight(self, text: str) -> None:
        """Find and scroll to highlighted text across all pages.

        Args:
            text: The text to find and scroll to.
        """
        if not self._pdf_path:
            return

        for page_num in range(self._total_pages):
            rects = pdf_processor.search_text_rects(
                self._pdf_path, page_num, text
            )
            if rects:
                self.go_to_page(page_num)
                self._page_label.set_highlight_rects(rects)
                # Scroll to first match
                x0, y0, _, _ = rects[0]
                self._scroll_area.ensureVisible(
                    int(x0 * self._zoom),
                    int(y0 * self._zoom),
                    50, 50,
                )
                return

    @property
    def current_page(self) -> int:
        """Return the current zero-based page index."""
        return self._current_page

    @property
    def pdf_document(self) -> Optional[pdf_processor.PDFDocument]:
        """Return the loaded PDF document."""
        return self._pdf_doc

    def _prev_page(self) -> None:
        if self._current_page > 0:
            self.go_to_page(self._current_page - 1)

    def _next_page(self) -> None:
        if self._current_page < self._total_pages - 1:
            self.go_to_page(self._current_page + 1)

    def _on_page_spin_changed(self, value: int) -> None:
        self.go_to_page(value - 1)

    def _zoom_in(self) -> None:
        self._zoom = min(self._zoom + 0.25, 5.0)
        self._zoom_label.setText(f"{int(self._zoom / 2.0 * 100)}%")
        self._render_current_page()

    def _zoom_out(self) -> None:
        self._zoom = max(self._zoom - 0.25, 0.5)
        self._zoom_label.setText(f"{int(self._zoom / 2.0 * 100)}%")
        self._render_current_page()
