"""Dark and light theme definitions for the application."""

LIGHT_THEME = """
QMainWindow, QWidget {
    background-color: #f5f5f5;
    color: #333333;
}
QMenuBar {
    background-color: #e0e0e0;
    color: #333333;
}
QMenuBar::item:selected {
    background-color: #c0c0c0;
}
QMenu {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
}
QMenu::item:selected {
    background-color: #e0e0e0;
}
QSplitter::handle {
    background-color: #cccccc;
}
QScrollArea {
    border: 1px solid #cccccc;
    background-color: #ffffff;
}
QTextBrowser {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 8px;
}
QPushButton {
    background-color: #e0e0e0;
    color: #333333;
    border: 1px solid #bbbbbb;
    padding: 5px 15px;
    border-radius: 3px;
}
QPushButton:hover {
    background-color: #d0d0d0;
}
QStatusBar {
    background-color: #e0e0e0;
    color: #333333;
}
QLabel {
    color: #333333;
}
QLineEdit {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 4px;
    border-radius: 3px;
}
QSpinBox {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 2px;
}
"""

DARK_THEME = """
QMainWindow, QWidget {
    background-color: #2b2b2b;
    color: #e0e0e0;
}
QMenuBar {
    background-color: #3c3c3c;
    color: #e0e0e0;
}
QMenuBar::item:selected {
    background-color: #505050;
}
QMenu {
    background-color: #3c3c3c;
    color: #e0e0e0;
    border: 1px solid #555555;
}
QMenu::item:selected {
    background-color: #505050;
}
QSplitter::handle {
    background-color: #555555;
}
QScrollArea {
    border: 1px solid #555555;
    background-color: #1e1e1e;
}
QTextBrowser {
    background-color: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #555555;
    padding: 8px;
}
QPushButton {
    background-color: #3c3c3c;
    color: #e0e0e0;
    border: 1px solid #555555;
    padding: 5px 15px;
    border-radius: 3px;
}
QPushButton:hover {
    background-color: #505050;
}
QStatusBar {
    background-color: #3c3c3c;
    color: #e0e0e0;
}
QLabel {
    color: #e0e0e0;
}
QLineEdit {
    background-color: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #555555;
    padding: 4px;
    border-radius: 3px;
}
QSpinBox {
    background-color: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #555555;
    padding: 2px;
}
"""
