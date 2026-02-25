# Gemini PDF Reader

A dual-pane desktop PDF reader with integrated Google Gemini Pro contextual explanations. Built with PyQt6, PyMuPDF, and the Google Generative AI SDK.

## Features

- **Dual-Pane Layout**: PDF viewer on the left, explanation panel on the right
- **Gemini Integration**: Right-click selected text to get AI-powered explanations, summaries, or definitions
- **Smart Context**: Automatically chunks large PDFs to fit within token limits, prioritizing pages near your selection
- **Cross-Reference Highlighting**: Gemini's references to the document are highlighted in both the explanation panel and the PDF viewer
- **Conversation History**: All explanations are preserved in a scrollable history for the current session
- **Dark Mode**: Toggle between light and dark themes with `Ctrl+D`
- **Export**: Save all explanations as a Markdown file
- **Keyboard Shortcuts**: `Ctrl+E` to explain selected text, `Ctrl+O` to open a PDF

## Installation

```bash
cd gemini-pdf-reader
pip install -r requirements.txt
```

## Configuration

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and add your Google Gemini API key:
   ```
   GEMINI_API_KEY=your_actual_key_here
   ```

Alternatively, launch the app and use **Help → Set API Key** to enter your key. It will be saved to `~/.gemini-pdf-reader/config.env`.

## Usage

```bash
python main.py
```

1. **Open a PDF**: `File → Open PDF...` or `Ctrl+O`
2. **Select text**: Click and drag on the PDF to select a passage
3. **Get explanation**: Right-click and choose "Explain with Gemini", "Summarize Selection", or "Define Term" — or press `Ctrl+E`
4. **View highlights**: Referenced text from the document is highlighted in yellow in both the explanation panel and the PDF viewer
5. **Export**: Click "Export Explanations" to save all session explanations as Markdown

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open PDF |
| `Ctrl+E` | Explain selected text |
| `Ctrl+D` | Toggle dark mode |
| `Ctrl+Q` | Quit |

## Project Structure

```
gemini-pdf-reader/
├── main.py                  # Entry point
├── ui/
│   ├── main_window.py       # Main window layout
│   ├── pdf_viewer.py        # PDF rendering + selection + highlighting
│   └── explanation_panel.py # Right-side explanation display
├── core/
│   ├── gemini_client.py     # Gemini API wrapper
│   ├── pdf_processor.py     # PDF text extraction + chunking
│   └── highlighter.py       # Cross-reference highlighting logic
├── utils/
│   ├── config.py            # API key management
│   └── themes.py            # Dark/light theme definitions
├── tests/
│   └── test_core.py         # Unit tests for core modules
├── requirements.txt
├── .env.example
└── README.md
```

## Error Handling

- **No API key**: Shows a clear message in the explanation panel with instructions
- **API rate limits**: Displays the error message from the API
- **PDF load failures**: Shows an error dialog
- **Empty selections**: Warns the user to select text first
- **Image-only PDFs**: Warns that no extractable text was found and suggests OCR

## Requirements

- Python 3.9+
- PyQt6
- PyMuPDF (fitz)
- google-generativeai
- python-dotenv
- markdown
