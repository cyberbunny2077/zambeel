"""Tests for storing and finding chunks."""

import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest

from zambeel.chunks import split_document
from zambeel.readers import read_document
from zambeel.storage import EmbeddingModel, SqliteStorage

FIXTURES = Path(__file__).parent / "fixtures"
MODEL = EmbeddingModel(name="handmade", version="1", dimensions=3)


def load(filename):
    document = read_document(FIXTURES / filename)
    return document, split_document(document)


@pytest.fixture
def path(tmp_path):
    return tmp_path / "test.db"


@pytest.mark.parametrize("filename", ["mietvertrag.pdf", "gym_membership.docx"])
def test_closest_chunk_is_found_after_reopening(path, filename):
    document, chunks = load(filename)
    vectors = [[1.0, 0.0, 0.0] for _ in chunks]
    vectors[4] = [0.0, 1.0, 0.0]
    vectors[5] = [0.0, 0.8, 0.6]

    with closing(SqliteStorage(path, MODEL)) as storage:
        storage.add_document(document, chunks, vectors)
    with closing(SqliteStorage(path, MODEL)) as storage:
        matches = storage.find_closest([0.0, 0.9, 0.1], limit=2)

    assert [match.chunk for match in matches] == [chunks[4], chunks[5]]
    assert matches[0].distance < matches[1].distance
    # The whole document is equal: filename, text, pages and headings.
    assert matches[0].document == document


def test_matches_come_from_the_right_document(path):
    contract, contract_chunks = load("mietvertrag.pdf")
    gym, gym_chunks = load("gym_membership.docx")

    with closing(SqliteStorage(path, MODEL)) as storage:
        storage.add_document(contract, contract_chunks[:1], [[1.0, 0.0, 0.0]])
        storage.add_document(gym, gym_chunks[:1], [[0.0, 1.0, 0.0]])
        matches = storage.find_closest([0.0, 1.0, 0.0])

    assert [match.document for match in matches] == [gym, contract]


@pytest.mark.parametrize(
    "bad_vectors",
    [[[1.0, 0.0, 0.0]], [[1.0, 0.0, 0.0], [1.0, 0.0]]],
    ids=["one vector missing", "one vector too short"],
)
def test_failed_save_leaves_nothing_behind(path, bad_vectors):
    document, chunks = load("mietvertrag.pdf")

    with closing(SqliteStorage(path, MODEL)) as storage:
        with pytest.raises((ValueError, sqlite3.Error)):
            storage.add_document(document, chunks[:2], bad_vectors)

    with closing(SqliteStorage(path, MODEL)) as storage:
        assert storage.find_closest([1.0, 0.0, 0.0]) == []
        for table in ("documents", "pages", "headings", "chunks", "vectors"):
            count = storage.connection.execute(f"SELECT count(*) FROM {table}")
            assert count.fetchone() == (0,)


@pytest.mark.parametrize(
    "other", [{"name": "other"}, {"version": "2"}, {"dimensions": 4}], ids=str
)
def test_another_embedding_model_is_refused(path, other):
    SqliteStorage(path, MODEL).close()
    with pytest.raises(ValueError, match="was made with"):
        SqliteStorage(path, replace(MODEL, **other))


def test_another_schema_version_is_refused(path):
    with closing(SqliteStorage(path, MODEL)) as storage:
        with storage.connection as db:
            db.execute("UPDATE info SET schema_version = 99")

    with pytest.raises(ValueError, match="schema version 99"):
        SqliteStorage(path, MODEL)
