import re


FENCED_CODE_BLOCK_RE = re.compile(r"(^|\n)```[\s\S]*?```(\n|$)", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
WINDOWS_PATH_RE = re.compile(r"\b[A-Za-z]:/[^\s`)\]>]+")
UNIX_PATH_RE = re.compile(r"(?<![A-Za-z]:)(?:(?<=\s)|(?<=^)|(?<=[(]))(?:/[^\s`)\]>]+|(?:[\w.-]+/)+[\w.-]+(?::\d+)?)")
HEADER_MARKER_RE = re.compile(r"(?m)^\s{0,3}#{1,6}\s*")
MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
ITALIC_RE = re.compile(r"\*(.+?)\*")
BULLET_MARKER_RE = re.compile(r"(?m)^\s*[-*]\s+")
NUMBERED_LIST_MARKER_RE = re.compile(r"(?m)^\s*\d+\.\s+")
HTML_TAG_RE = re.compile(r"<[^>]+>")
TABLE_ROW_RE = re.compile(r"(?m)^\s*\|.*\|\s*(?:\n|$)")
HORIZONTAL_RULE_RE = re.compile(r"(?m)^\s*(?:---+|\*\*\*+)\s*(?:\n|$)")
MULTI_SPACE_RE = re.compile(r"[^\S\r\n]{2,}")
PARAGRAPH_BREAK_RE = re.compile(r"\n{2,}")
EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")
TRAILING_WHITESPACE_RE = re.compile(r"[ \t]+$", re.MULTILINE)


def clean_text(text: str) -> str:
    text = FENCED_CODE_BLOCK_RE.sub(_replace_fenced_code_block, text)
    text = INLINE_CODE_RE.sub("", text)
    text = WINDOWS_PATH_RE.sub("", text)
    text = UNIX_PATH_RE.sub("", text)
    text = HEADER_MARKER_RE.sub("", text)
    text = MARKDOWN_LINK_RE.sub(r"\1", text)
    text = BOLD_RE.sub(r"\1", text)
    text = ITALIC_RE.sub(r"\1", text)
    text = BULLET_MARKER_RE.sub("", text)
    text = NUMBERED_LIST_MARKER_RE.sub("", text)
    text = HTML_TAG_RE.sub("", text)
    text = TABLE_ROW_RE.sub("", text)
    text = HORIZONTAL_RULE_RE.sub("", text)
    # Fix mojibake FIRST (UTF-8 bytes decoded as latin-1/cp1252) — must run before other replacements
    text = text.replace("\u00e2\u20ac\u201c", " ")  # em dash â€"
    text = text.replace("\u00e2\u20ac\u201d", " ")  # em dash â€�
    text = text.replace("\u00e2\u20ac\u2122", "'")  # right single quote â€™
    text = text.replace("\u00e2\u20ac\u0153", '"')  # left double quote â€œ
    text = text.replace("\u00e2\u20ac\u009d", '"')  # right double quote â€�
    text = text.replace("\u00e2\u20ac\u2018", " ")  # en dash â€˜
    text = text.replace("\u00e2\u20ac\u00a6", "...")  # ellipsis â€¦
    # Clean up any remaining mojibake fragments
    text = text.replace("\u00e2\u20ac", " ")
    # Replace Unicode punctuation with ASCII equivalents
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201C", '"').replace("\u201D", '"')
    text = text.replace("\u2026", "...").replace("\u00b7", " ")
    # Remove all dash variants (em, en, horizontal bar, minus, hyphen-minus, figure dash, etc.)
    text = re.sub(r'[\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uFE58\uFE63\uFF0D\-]+', ' ', text)
    text = MULTI_SPACE_RE.sub(" ", text)
    text = PARAGRAPH_BREAK_RE.sub("... ", text)
    text = TRAILING_WHITESPACE_RE.sub("", text)
    return text.strip()


def _replace_fenced_code_block(match: re.Match[str]) -> str:
    leading, trailing = match.groups()
    if leading == "\n" and trailing == "\n":
        return "\n"
    return ""
