#!/usr/bin/env python3
"""Gemini PDF Reader — Entry point.

A dual-pane desktop PDF reader with Google Gemini Pro
contextual explanations.
"""

import sys

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> None:
    """Launch the application."""
    app = QApplication(sys.argv)
    app.setApplicationName("Gemini PDF Reader")
    app.setApplicationVersion("1.0.0")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
