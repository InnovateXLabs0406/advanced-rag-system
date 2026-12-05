import re
import unicodedata


def clean_text(value: str) -> str:
    """Normalize extracted text while preserving paragraph boundaries."""

    normalized = unicodedata.normalize("NFKC", value).replace("\r\n", "\n")
    normalized = re.sub(r"[\t\f\v ]+", " ", normalized)
    normalized = re.sub(r" *\n *", "\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()
