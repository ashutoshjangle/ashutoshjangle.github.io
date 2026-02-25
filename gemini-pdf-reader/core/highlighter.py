"""Cross-reference highlighting logic.

Parses <highlight>...</highlight> tags from Gemini responses and provides
utilities for rendering highlighted text in both the explanation panel
and the PDF viewer.
"""

import re
from dataclasses import dataclass
from typing import List


@dataclass
class HighlightSegment:
    """A segment of text extracted from <highlight> tags."""
    text: str


def extract_highlights(response_text: str) -> List[HighlightSegment]:
    """Extract all <highlight>-tagged text from a Gemini response.

    Args:
        response_text: The raw response from Gemini.

    Returns:
        List of HighlightSegment objects.
    """
    pattern = re.compile(r"<highlight>(.*?)</highlight>", re.DOTALL)
    return [HighlightSegment(text=m.group(1).strip()) for m in pattern.finditer(response_text)]


def response_to_html(response_text: str) -> str:
    """Convert a Gemini response to HTML with highlighted segments styled.

    Replaces <highlight>...</highlight> tags with styled <span> elements
    and converts basic Markdown formatting to HTML.

    Args:
        response_text: The raw response from Gemini.

    Returns:
        HTML string suitable for rendering in a QTextBrowser.
    """
    import markdown

    # Temporarily replace highlight tags with placeholders
    placeholder_map: dict[str, str] = {}
    counter = 0

    def _replace_highlight(m: re.Match) -> str:
        nonlocal counter
        key = f"GEMINIHIGHLIGHT{counter}ENDHIGHLIGHT"
        text = m.group(1).strip()
        placeholder_map[key] = (
            f'<span style="background-color: #fff3cd; padding: 2px 4px; '
            f'border-radius: 3px; cursor: pointer;" '
            f'class="highlight-ref">{text}</span>'
        )
        counter += 1
        return key

    text = re.sub(
        r"<highlight>(.*?)</highlight>",
        _replace_highlight,
        response_text,
        flags=re.DOTALL,
    )

    # Convert Markdown to HTML
    html = markdown.markdown(text, extensions=["extra", "nl2br"])

    # Restore highlights
    for key, replacement in placeholder_map.items():
        html = html.replace(key, replacement)

    return html
