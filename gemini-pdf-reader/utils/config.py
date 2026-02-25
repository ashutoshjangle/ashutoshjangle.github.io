"""API key management and application configuration."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


CONFIG_DIR = Path.home() / ".gemini-pdf-reader"
CONFIG_FILE = CONFIG_DIR / "config.env"


def _ensure_config_dir() -> None:
    """Create the config directory if it doesn't exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_api_key() -> Optional[str]:
    """Load the Gemini API key from environment or config file.

    Checks in order:
    1. GEMINI_API_KEY environment variable
    2. .env file in current directory
    3. User config file (~/.gemini-pdf-reader/config.env)

    Returns:
        The API key string, or None if not found.
    """
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY")
    if key and key != "your_key_here":
        return key

    if CONFIG_FILE.exists():
        load_dotenv(CONFIG_FILE)
        key = os.getenv("GEMINI_API_KEY")
        if key and key != "your_key_here":
            return key

    return None


def save_api_key(api_key: str) -> None:
    """Save the API key to the user config file.

    Args:
        api_key: The Gemini API key to save.
    """
    _ensure_config_dir()
    CONFIG_FILE.write_text(f"GEMINI_API_KEY={api_key}\n")
    os.environ["GEMINI_API_KEY"] = api_key
