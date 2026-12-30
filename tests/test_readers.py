"""Tests for reading PDF and DOCX files."""

import re
import tomllib
from pathlib import Path

import pytest

from zambeel.readers import read_document

FIXTURES = Path(__file__).parent / "fixtures"


def load_answerable():
    questions = []
    for name in ("practice", "translation", "final"):
        text = (FIXTURES / f"{name}_questions.toml").read_text(encoding="utf-8")
        questions += tomllib.loads(text)["questions"]
    return [q for q in questions if q["answerable"]]


def find(passage, text):
    """Find a passage, allowing line breaks where it has spaces."""
    pattern = r"\s+".join(re.escape(word) for word in passage.split())
    return re.search(pattern, text)


@pytest.mark.parametrize("question", load_answerable(), ids=lambda q: q["id"])
def test_passage_is_found_with_its_page_and_heading(question):
    # Some questions expect passages from several files.
    for expected in question.get("passages", [question]):
        document = read_document(FIXTURES / expected["file"])
        match = find(expected["passage"], document.text)

        assert match
        assert document.page_at(match.start()) == expected.get("page")
        assert document.heading_at(match.start()) == expected["heading"]


def test_docx_table_row_stays_together():
    document = read_document(FIXTURES / "gym_membership.docx")
    assert "Sauna package | €8.00\n" in document.text


def test_unsupported_file_is_rejected():
    with pytest.raises(ValueError, match="only PDF and DOCX"):
        read_document(Path("notes.txt"))
