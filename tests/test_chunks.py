"""Tests for splitting documents into chunks."""

from itertools import pairwise
from pathlib import Path

import pytest

from zambeel.chunks import split_document
from zambeel.documents import Document, Heading, Page
from zambeel.readers import read_document

FIXTURES = Path(__file__).parent / "fixtures"
FILES = [
    "employment_contract.pdf",
    "gym_membership.docx",
    "haftpflichtversicherung.docx",
    "mietvertrag.pdf",
]


def make_document(text, pages=(), headings=()):
    return Document("test.pdf", text, pages, headings)


@pytest.mark.parametrize("filename", FILES)
def test_chunks_match_the_text_and_overlap(filename):
    document = read_document(FIXTURES / filename)
    chunks = split_document(document)

    assert chunks[0].start == 0
    assert chunks[-1].end == len(document.text)
    for chunk in chunks:
        assert chunk.text == document.text[chunk.start : chunk.end]
        assert len(chunk.text) <= 800
    for previous, following in pairwise(chunks):
        assert previous.start < following.start < previous.end < following.end


@pytest.mark.parametrize("filename", FILES)
def test_words_are_not_cut(filename):
    document = read_document(FIXTURES / filename)
    words = set(document.text.split())

    for chunk in split_document(document):
        assert set(chunk.text.split()) <= words


def test_chunks_keep_the_page_and_heading_where_they_start():
    first = "Rent\n" + "one " * 10 + "\n"
    second = "Pets\n" + "two " * 10 + "\n"
    document = make_document(
        first + second,
        pages=(Page(1, 0), Page(2, len(first))),
        headings=(Heading("Rent", 0), Heading("Pets", len(first))),
    )
    chunks = split_document(document, size=30, overlap=8)

    assert (chunks[0].page, chunks[0].heading) == (1, "Rent")
    assert (chunks[-1].page, chunks[-1].heading) == (2, "Pets")


def test_short_text_becomes_one_chunk():
    chunks = split_document(make_document("Hello world\n"))
    assert [chunk.text for chunk in chunks] == ["Hello world\n"]


def test_text_without_spaces_is_still_split():
    text = "x" * 2000
    chunks = split_document(make_document(text))

    assert chunks[-1].end == len(text)
    assert all(len(chunk.text) <= 800 for chunk in chunks)


def test_overlap_must_be_smaller_than_half_the_size():
    with pytest.raises(ValueError, match="overlap"):
        split_document(make_document("text"), size=100, overlap=50)
