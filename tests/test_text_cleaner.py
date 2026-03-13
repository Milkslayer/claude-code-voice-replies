from tts.text_cleaner import clean_text


def test_strips_fenced_code_blocks():
    text = "Before\n```python\nprint('hello')\n```\nAfter"

    assert clean_text(text) == "Before\nAfter"


def test_strips_fenced_code_blocks_no_language():
    text = "Start\n```\nraw block\n```\nEnd"

    assert clean_text(text) == "Start\nEnd"


def test_strips_inline_code():
    text = "Use `python -m pytest` here."

    assert clean_text(text) == "Use here."


def test_strips_file_paths_unix():
    text = "Run /usr/bin/python or src/main.py for the command."

    assert clean_text(text) == "Run or for the command."


def test_strips_file_paths_windows():
    text = "Open C:/projects/voice-test/tests/test_text_cleaner.py now."

    assert clean_text(text) == "Open now."


def test_strips_file_paths_with_line_numbers():
    text = "See src/main.py:42 and /usr/bin/python:7 for details."

    assert clean_text(text) == "See and for details."


def test_strips_header_markers():
    text = "### Heading\n## Another"

    assert clean_text(text) == "Heading\nAnother"


def test_strips_markdown_links():
    text = "Read [the docs](https://example.com/docs) next."

    assert clean_text(text) == "Read the docs next."


def test_strips_bold_italic():
    text = "This is **bold** and *italic* text."

    assert clean_text(text) == "This is bold and italic text."


def test_strips_bullet_markers():
    text = "- first item\n* second item"

    assert clean_text(text) == "first item\nsecond item"


def test_strips_numbered_list_markers():
    text = "1. first item\n23. second item"

    assert clean_text(text) == "first item\nsecond item"


def test_strips_html_tags():
    text = "<p>Hello <strong>world</strong></p>"

    assert clean_text(text) == "Hello world"


def test_strips_table_markup():
    text = "Keep this\n| col1 | col2 |\n| --- | --- |\nAnd this"

    assert clean_text(text) == "Keep this\nAnd this"


def test_strips_horizontal_rules():
    text = "Before\n---\nAfter"

    assert clean_text(text) == "Before\nAfter"


def test_strips_horizontal_rules_asterisks():
    text = "Before\n***\nAfter"

    assert clean_text(text) == "Before\nAfter"


def test_collapses_excess_whitespace():
    text = "Too    many   spaces\n\n\n\nand trailing   \nspace   "

    assert clean_text(text) == "Too many spaces... and trailing\nspace"


def test_full_response_integration():
    text = """### Summary
- **Status**: See [build log](https://example.com) at C:/projects/app.py:14

Run `pytest` before shipping.

| Name | Value |
| --- | --- |

<div>Done</div>

***

```bash
echo hidden
```
"""

    assert clean_text(text) == "Summary\nStatus: See build log at ... Run before shipping.\nDone"


def test_empty_after_cleaning():
    text = "```python\npass\n```\n***\n| only | table |"

    assert clean_text(text) == ""


def test_short_response():
    text = "Short response."

    assert clean_text(text) == "Short response."
