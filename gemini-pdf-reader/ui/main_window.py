"""Main window layout for the Gemini PDF Reader."""

from typing import Optional

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QMessageBox,
    QStatusBar,
    QApplication,
)

from core.gemini_client import GeminiClient
from core.highlighter import extract_highlights
from core.pdf_processor import PDFDocument, chunk_text
from ui.pdf_viewer import PDFViewer
from ui.explanation_panel import ExplanationPanel
from utils.config import load_api_key, save_api_key
from utils.themes import LIGHT_THEME, DARK_THEME


class GeminiWorker(QThread):
    """Background thread for Gemini API calls."""

    finished = pyqtSignal(str, str)  # (query, response)
    error = pyqtSignal(str)

    def __init__(
        self,
        client: GeminiClient,
        action: str,
        context: str,
        selected_text: str,
    ) -> None:
        super().__init__()
        self._client = client
        self._action = action
        self._context = context
        self._selected = selected_text

    def run(self) -> None:
        """Execute the Gemini API call."""
        try:
            if self._action == "explain":
                result = self._client.explain(self._context, self._selected)
            elif self._action == "summarize":
                result = self._client.summarize(self._context, self._selected)
            elif self._action == "define":
                result = self._client.define(self._context, self._selected)
            else:
                result = self._client.explain(self._context, self._selected)
            self.finished.emit(self._selected, result)
        except Exception as exc:
            self.error.emit(str(exc))


class MainWindow(QMainWindow):
    """Main application window with dual-pane layout."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Gemini PDF Reader")
        self.setMinimumSize(1200, 700)

        self._gemini_client: Optional[GeminiClient] = None
        self._pdf_doc: Optional[PDFDocument] = None
        self._dark_mode = False
        self._worker: Optional[GeminiWorker] = None

        self._setup_ui()
        self._setup_menu()
        self._setup_shortcuts()
        self._setup_statusbar()
        self._try_init_gemini()

        # Apply default theme
        self.setStyleSheet(LIGHT_THEME)

    def _setup_ui(self) -> None:
        """Build the main dual-pane layout."""
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self._pdf_viewer = PDFViewer()
        self._pdf_viewer.explain_requested.connect(
            lambda text: self._ask_gemini("explain", text)
        )
        self._pdf_viewer.summarize_requested.connect(
            lambda text: self._ask_gemini("summarize", text)
        )
        self._pdf_viewer.define_requested.connect(
            lambda text: self._ask_gemini("define", text)
        )

        self._explanation_panel = ExplanationPanel()

        splitter.addWidget(self._pdf_viewer)
        splitter.addWidget(self._explanation_panel)
        splitter.setSizes([700, 500])

        self.setCentralWidget(splitter)

    def _setup_menu(self) -> None:
        """Create the menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")

        open_action = QAction("Open PDF...", self)
        open_action.setShortcut(QKeySequence("Ctrl+O"))
        open_action.triggered.connect(self._open_pdf)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        exit_action = QAction("Exit", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("View")

        dark_mode_action = QAction("Toggle Dark Mode", self)
        dark_mode_action.setShortcut(QKeySequence("Ctrl+D"))
        dark_mode_action.triggered.connect(self._toggle_dark_mode)
        view_menu.addAction(dark_mode_action)

        # Help menu
        help_menu = menubar.addMenu("Help")

        api_key_action = QAction("Set API Key...", self)
        api_key_action.triggered.connect(self._set_api_key)
        help_menu.addAction(api_key_action)

        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_shortcuts(self) -> None:
        """Register keyboard shortcuts."""
        explain_shortcut = QAction("Explain Selection", self)
        explain_shortcut.setShortcut(QKeySequence("Ctrl+E"))
        explain_shortcut.triggered.connect(self._explain_shortcut)
        self.addAction(explain_shortcut)

    def _setup_statusbar(self) -> None:
        """Create the status bar."""
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._statusbar.showMessage("Ready")

    def _try_init_gemini(self) -> None:
        """Attempt to initialize the Gemini client."""
        api_key = load_api_key()
        if api_key:
            try:
                self._gemini_client = GeminiClient(api_key)
                self._update_status()
            except ValueError:
                self._gemini_client = None
        else:
            self._gemini_client = None
        self._update_status()

    def _open_pdf(self) -> None:
        """Open a PDF file via file dialog."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Open PDF", "", "PDF Files (*.pdf);;All Files (*)"
        )
        if not path:
            return

        try:
            self._pdf_doc = self._pdf_viewer.load_pdf(path)
            if not self._pdf_doc.has_text:
                QMessageBox.warning(
                    self,
                    "No Text Found",
                    "This PDF does not contain extractable text. "
                    "It may be a scanned/image PDF. Consider using OCR "
                    "software to extract text first.",
                )
            self._update_status()
        except Exception as exc:
            QMessageBox.critical(
                self, "Error", f"Failed to open PDF:\n{exc}"
            )

    def _ask_gemini(self, action: str, selected_text: str) -> None:
        """Send a request to Gemini in a background thread.

        Args:
            action: One of 'explain', 'summarize', 'define'.
            selected_text: The user-selected text.
        """
        if not selected_text.strip():
            self._explanation_panel.show_error("No text selected.")
            return

        if not self._gemini_client:
            self._explanation_panel.show_error(
                "No Gemini API key configured. Use Help → Set API Key."
            )
            return

        if not self._pdf_doc:
            self._explanation_panel.show_error("No PDF loaded.")
            return

        self._explanation_panel.show_loading()
        self._statusbar.showMessage(f"Asking Gemini to {action}...")

        context = chunk_text(
            self._pdf_doc, self._pdf_viewer.current_page
        )

        self._worker = GeminiWorker(
            self._gemini_client, action, context, selected_text
        )
        self._worker.finished.connect(self._on_gemini_response)
        self._worker.error.connect(self._on_gemini_error)
        self._worker.start()

    def _on_gemini_response(self, query: str, response: str) -> None:
        """Handle a successful Gemini response.

        Args:
            query: The original query text.
            response: The Gemini response text.
        """
        highlights = self._explanation_panel.show_explanation(query, response)
        self._pdf_viewer.highlight_references(highlights)
        self._statusbar.showMessage("Explanation received.", 5000)

    def _on_gemini_error(self, message: str) -> None:
        """Handle a Gemini API error.

        Args:
            message: Error message.
        """
        self._explanation_panel.show_error(message)
        self._statusbar.showMessage("Error getting explanation.", 5000)

    def _explain_shortcut(self) -> None:
        """Handle Ctrl+E shortcut — explain selected text."""
        # Try to get selected text from the PDF viewer
        label = self._pdf_viewer._page_label
        text = label._get_selected_text()
        if text:
            self._ask_gemini("explain", text)

    def _toggle_dark_mode(self) -> None:
        """Toggle between dark and light themes."""
        self._dark_mode = not self._dark_mode
        app = QApplication.instance()
        if app:
            if self._dark_mode:
                self.setStyleSheet(DARK_THEME)
            else:
                self.setStyleSheet(LIGHT_THEME)

    def _set_api_key(self) -> None:
        """Prompt the user to enter their Gemini API key."""
        key, ok = QInputDialog.getText(
            self,
            "Set Gemini API Key",
            "Enter your Google Gemini API key:",
            QLineEdit.EchoMode.Password,
        )
        if ok and key.strip():
            save_api_key(key.strip())
            try:
                self._gemini_client = GeminiClient(key.strip())
                QMessageBox.information(
                    self, "Success", "API key saved and validated."
                )
            except ValueError as exc:
                QMessageBox.warning(self, "Error", str(exc))
            self._update_status()

    def _show_about(self) -> None:
        """Show the about dialog."""
        QMessageBox.about(
            self,
            "About Gemini PDF Reader",
            "Gemini PDF Reader v1.0\n\n"
            "A dual-pane PDF reader with Google Gemini Pro\n"
            "contextual explanations.\n\n"
            "Built with PyQt6, PyMuPDF, and Google Generative AI.",
        )

    def _update_status(self) -> None:
        """Update the status bar with current state."""
        parts = ["Ready"]
        if self._pdf_doc:
            parts.append(f"PDF: {self._pdf_doc.path.split('/')[-1]}")
        else:
            parts.append("No PDF loaded")
        if self._gemini_client:
            parts.append("Gemini: ✓")
        else:
            parts.append("Gemini: ✗ (no API key)")
        self._statusbar.showMessage(" | ".join(parts))
