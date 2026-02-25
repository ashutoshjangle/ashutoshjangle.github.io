"""Google Gemini API client wrapper."""

from typing import Optional

import google.generativeai as genai

from utils.config import load_api_key


EXPLAIN_PROMPT = (
    "You are a document reading assistant. The user is reading the following "
    "document:\n\n{context}\n\n"
    "They have selected the following passage and want it explained in the "
    "context of this document:\n\n\"{selected}\"\n\n"
    "Explain this passage clearly. Reference specific parts of the document "
    "to support your explanation. When you reference text from the document, "
    "wrap it in <highlight>...</highlight> tags so the app can identify and "
    "highlight those sections in the PDF viewer."
)

SUMMARIZE_PROMPT = (
    "You are a document reading assistant. The user is reading the following "
    "document:\n\n{context}\n\n"
    "They have selected the following passage and want a concise summary:\n\n"
    "\"{selected}\"\n\n"
    "Provide a clear, concise summary. When you reference text from the "
    "document, wrap it in <highlight>...</highlight> tags."
)

DEFINE_PROMPT = (
    "You are a document reading assistant. The user is reading the following "
    "document:\n\n{context}\n\n"
    "They want you to define the following term/phrase in the context of this "
    "document:\n\n\"{selected}\"\n\n"
    "Provide a clear definition. When you reference text from the document, "
    "wrap it in <highlight>...</highlight> tags."
)


class GeminiClient:
    """Wrapper around the Google Generative AI SDK for Gemini Pro."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        """Initialize the Gemini client.

        Args:
            api_key: Optional API key. If not provided, attempts to load
                from environment/config.

        Raises:
            ValueError: If no API key is available.
        """
        self._api_key = api_key or load_api_key()
        if not self._api_key:
            raise ValueError(
                "No Gemini API key found. Please set GEMINI_API_KEY in your "
                ".env file or enter it in the application settings."
            )
        genai.configure(api_key=self._api_key)
        self._model = genai.GenerativeModel("gemini-1.5-pro")

    def explain(self, context: str, selected_text: str) -> str:
        """Ask Gemini to explain selected text in context.

        Args:
            context: The full (or chunked) document text.
            selected_text: The user-selected passage.

        Returns:
            Gemini's explanation as a string.
        """
        return self._query(EXPLAIN_PROMPT, context, selected_text)

    def summarize(self, context: str, selected_text: str) -> str:
        """Ask Gemini to summarize selected text.

        Args:
            context: The full (or chunked) document text.
            selected_text: The user-selected passage.

        Returns:
            Gemini's summary as a string.
        """
        return self._query(SUMMARIZE_PROMPT, context, selected_text)

    def define(self, context: str, selected_text: str) -> str:
        """Ask Gemini to define a term from the document.

        Args:
            context: The full (or chunked) document text.
            selected_text: The term or phrase to define.

        Returns:
            Gemini's definition as a string.
        """
        return self._query(DEFINE_PROMPT, context, selected_text)

    def _query(self, prompt_template: str, context: str, selected: str) -> str:
        """Send a prompt to Gemini and return the response text.

        Args:
            prompt_template: Prompt template with {context} and {selected}.
            context: Document context.
            selected: Selected text.

        Returns:
            The model's response text.

        Raises:
            RuntimeError: On API errors.
        """
        prompt = prompt_template.format(context=context, selected=selected)
        try:
            response = self._model.generate_content(prompt)
            return response.text
        except Exception as exc:
            raise RuntimeError(f"Gemini API error: {exc}") from exc
