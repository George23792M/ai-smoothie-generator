import re
import string


def normalize_text(text: str, _table=str.maketrans("", "", string.punctuation)) -> str:
    """Lowercase and remove punctuation using a cached translation table."""
    return text.lower().translate(_table)


def strip_markdown_text(text: str) -> str:
    """
    Remove simple markdown formatting from plain-text email content.

    Keeps line breaks intact while removing bold/italic markers and common
    bullet prefixes.
    """

    if not text:
        return text

    cleaned = text.replace("**", "").replace("__", "").replace("`", "")
    cleaned = re.sub(r"(?m)^\s*[-*+]\s+", "", cleaned)
    cleaned = re.sub(r"(?m)^\s*\d+\.\s+", "", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
