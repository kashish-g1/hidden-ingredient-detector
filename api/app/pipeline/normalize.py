import re
import unicodedata

LINE_BREAK_HYPHEN = re.compile(r"(?<=\w)-\s+(?=\w)")
ZERO_INSIDE_WORD = re.compile(r"(?<=[a-z])0(?=[a-z])")
ONE_INSIDE_WORD = re.compile(r"(?<=[a-z])1(?=[a-z])")
APOSTROPHE = re.compile(r"['’`]")
PUNCTUATION = re.compile(r"[^\w\s]")


def normalize_name(name: str) -> str:
    """Return a simple form of an ingredient name, used only for comparing."""
    text = unicodedata.normalize("NFKC", name).lower()
    text = LINE_BREAK_HYPHEN.sub("", text)
    text = ZERO_INSIDE_WORD.sub("o", text)
    text = ONE_INSIDE_WORD.sub("l", text)
    text = APOSTROPHE.sub("", text)
    text = PUNCTUATION.sub(" ", text)
    return " ".join(text.split())
