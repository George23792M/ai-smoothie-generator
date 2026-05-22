import string


def normalize_text(text: str, _table=str.maketrans("", "", string.punctuation)) -> str:
    """Lowercase and remove punctuation using a cached translation table."""
    return text.lower().translate(_table)
