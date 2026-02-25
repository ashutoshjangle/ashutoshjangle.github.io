"""Explanation panel for displaying Gemini responses."""

from typing import List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTextBrowser,
    QPushButton,
    QProgressBar,
    QFileDialog,
)

from core.highlighter import HighlightSegment, extract_highlights, response_to_html


class ExplanationPanel(QWidget):
    """Right-side panel displaying Gemini explanations with history."""

    highlight_clicked = pyqtSignal(str)  # Emitted when user clicks a highlight

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._history: List[dict] = []  # List of {"query": ..., "html": ..., "raw": ...}
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Build the panel layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        header = QLabel("Explanation Panel")
        header.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        layout.addWidget(header)

        # Progress bar (hidden by default)
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 0)  # Indeterminate
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setFixedHeight(6)
        self._progress_bar.hide()
        layout.addWidget(self._progress_bar)

        self._loading_label = QLabel("Asking Gemini...")
        self._loading_label.setStyleSheet("color: #888; font-style: italic;")
        self._loading_label.hide()
        layout.addWidget(self._loading_label)

        # Text browser for explanation
        self._browser = QTextBrowser()
        self._browser.setOpenExternalLinks(False)
        self._browser.setReadOnly(True)
        self._browser.anchorClicked.connect(self._on_anchor_clicked)
        self._browser.setHtml(
            '<p style="color: #888;">Open a PDF and select text to get started.</p>'
        )
        layout.addWidget(self._browser)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        self._clear_btn = QPushButton("Clear History")
        self._clear_btn.clicked.connect(self.clear_history)

        self._export_btn = QPushButton("Export Explanations")
        self._export_btn.clicked.connect(self._export_explanations)

        btn_layout.addWidget(self._clear_btn)
        btn_layout.addWidget(self._export_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def show_loading(self) -> None:
        """Show the loading indicator."""
        self._progress_bar.show()
        self._loading_label.show()

    def hide_loading(self) -> None:
        """Hide the loading indicator."""
        self._progress_bar.hide()
        self._loading_label.hide()

    def show_explanation(
        self, query: str, response_text: str
    ) -> List[HighlightSegment]:
        """Display a Gemini response and return highlight segments.

        Args:
            query: The user's original query/selection.
            response_text: Raw response text from Gemini.

        Returns:
            List of HighlightSegment objects found in the response.
        """
        self.hide_loading()
        html = response_to_html(response_text)
        highlights = extract_highlights(response_text)

        entry = {"query": query, "html": html, "raw": response_text}
        self._history.append(entry)

        self._render_history()
        return highlights

    def show_error(self, message: str) -> None:
        """Display an error message.

        Args:
            message: Error message to display.
        """
        self.hide_loading()
        error_html = (
            f'<div style="border: 1px solid #f44336; padding: 10px; '
            f'border-radius: 5px; background: #ffebee; color: #b71c1c;">'
            f"<b>Error:</b> {message}</div>"
        )
        self._browser.setHtml(error_html + self._get_history_html())

    def clear_history(self) -> None:
        """Clear all explanation history."""
        self._history.clear()
        self._browser.setHtml(
            '<p style="color: #888;">History cleared. Select text to get a new explanation.</p>'
        )

    def _render_history(self) -> None:
        """Render the full conversation history."""
        html_parts = []
        for i, entry in enumerate(reversed(self._history)):
            idx = len(self._history) - i
            html_parts.append(
                f'<div style="margin-bottom: 16px; padding: 10px; '
                f'border: 1px solid #ddd; border-radius: 5px;">'
                f'<div style="font-size: 12px; color: #888; margin-bottom: 6px;">'
                f"#{idx} — Query: <i>{entry['query'][:80]}...</i></div>"
                f"{entry['html']}</div>"
            )
        self._browser.setHtml("".join(html_parts))
        # Scroll to top (most recent)
        cursor = self._browser.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self._browser.setTextCursor(cursor)

    def _get_history_html(self) -> str:
        """Build HTML for all history entries."""
        parts = []
        for i, entry in enumerate(reversed(self._history)):
            idx = len(self._history) - i
            parts.append(
                f'<div style="margin-bottom: 16px; padding: 10px; '
                f'border: 1px solid #ddd; border-radius: 5px;">'
                f'<div style="font-size: 12px; color: #888; margin-bottom: 6px;">'
                f"#{idx} — Query: <i>{entry['query'][:80]}...</i></div>"
                f"{entry['html']}</div>"
            )
        return "".join(parts)

    def _on_anchor_clicked(self, url) -> None:
        """Handle clicks on links in the explanation."""
        pass  # External links are disabled

    def _export_explanations(self) -> None:
        """Export all explanations to a Markdown file."""
        if not self._history:
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Explanations",
            "explanations.md",
            "Markdown Files (*.md);;All Files (*)",
        )
        if not path:
            return

        lines = ["# Gemini PDF Reader — Exported Explanations\n\n"]
        for i, entry in enumerate(self._history, 1):
            lines.append(f"## Explanation #{i}\n\n")
            lines.append(f"**Query:** {entry['query']}\n\n")
            lines.append(f"{entry['raw']}\n\n---\n\n")

        with open(path, "w", encoding="utf-8") as f:
            f.writelines(lines)
