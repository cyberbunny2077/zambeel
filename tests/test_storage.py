"""Tests for storing and finding chunks."""

import sqlite3
import sys
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest

from zambeel.chunks import split_document
from zambeel.readers import read_document
from zambeel.storage import EmbeddingModel, Original, SqliteStorage

FIXTURES = Path(__file__).parent / "fixtures"
MODEL = EmbeddingModel(name="handmade", version="1", dimensions=3)


def original(name):
    return Original(Path(f"/documents/{name}"), fingerprint=name, modified=0.0)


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
        storage.save_document(document, chunks, vectors, [original(filename)])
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
        storage.save_document(
            contract, contract_chunks[:1], [[1.0, 0.0, 0.0]], [original("contract")]
        )
        storage.save_document(
            gym, gym_chunks[:1], [[0.0, 1.0, 0.0]], [original("gym")]
        )
        matches = storage.find_closest([0.0, 1.0, 0.0])

    assert [match.document for match in matches] == [gym, contract]


def test_upper_and_lower_case_are_one_place_on_windows(path):
    document, chunks = load("gym_membership.docx")
    with closing(SqliteStorage(path, MODEL)) as storage:
        for name in ("rent.docx", "RENT.docx"):
            place = replace(original(name), fingerprint="same")
            storage.save_document(document, chunks[:1], [[1.0, 0.0, 0.0]], [place])
        (count,) = storage.connection.execute(
            "SELECT count(*) FROM originals"
        ).fetchone()
    assert count == (1 if sys.platform == "win32" else 2)


@pytest.mark.parametrize(
    "bad_vectors",
    [[[1.0, 0.0, 0.0]], [[1.0, 0.0, 0.0], [1.0, 0.0]]],
    ids=["one vector missing", "one vector too short"],
)
def test_failed_save_leaves_nothing_behind(path, bad_vectors):
    document, chunks = load("mietvertrag.pdf")

    with closing(SqliteStorage(path, MODEL)) as storage:
        with pytest.raises((ValueError, sqlite3.Error)):
            storage.save_document(document, chunks[:2], bad_vectors, [original("a")])

    with closing(SqliteStorage(path, MODEL)) as storage:
        assert storage.find_closest([1.0, 0.0, 0.0]) == []
        tables = "documents originals pages headings chunks vectors warnings"
        for table in tables.split():
            count = storage.connection.execute(f"SELECT count(*) FROM {table}")
            assert count.fetchone() == (0,)


@pytest.mark.parametrize(
    "other", [{"name": "other"}, {"version": "2"}, {"dimensions": 4}], ids=str
)
def test_another_embedding_model_is_refused(path, other):
    SqliteStorage(path, MODEL).close()
    with pytest.raises(ValueError, match="were made with the model handmade") as error:
        SqliteStorage(path, replace(MODEL, **other))
    assert "Do not delete the old database" in str(error.value)


@pytest.mark.parametrize(
    "version, message",
    [(1, "Do not delete the old database"), (99, "update Zambeel")],
    ids=["older", "newer"],
)
def test_another_schema_version_is_refused(path, version, message):
    with closing(SqliteStorage(path, MODEL)) as storage:
        with storage.connection as db:
            db.execute("UPDATE info SET schema_version = ?", (version,))

    with pytest.raises(ValueError, match=message):
        SqliteStorage(path, MODEL)


def test_file_that_is_no_database_is_refused(path):
    path.write_text("These are my notes. " * 100, encoding="utf-8")
    with pytest.raises(ValueError, match="is not a Zambeel database"):
        SqliteStorage(path, MODEL)
    assert path.read_text(encoding="utf-8").startswith("These are my notes.")


def test_database_of_another_program_is_refused(path):
    with closing(sqlite3.connect(path)) as other:
        other.execute("CREATE TABLE info (schema_version INTEGER)")
    with pytest.raises(ValueError, match="is not a Zambeel database"):
        SqliteStorage(path, MODEL)
