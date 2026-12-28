"""Save documents, chunks and vectors, and find the closest chunks."""

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import sqlite_vec

from zambeel.chunks import Chunk
from zambeel.documents import Document, Heading, Page

# Increase this whenever the tables below change.
SCHEMA_VERSION = 1

TABLES = """
CREATE TABLE info (
    schema_version INTEGER NOT NULL,
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    dimensions INTEGER NOT NULL
);
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    filename TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE pages (
    document_id INTEGER NOT NULL REFERENCES documents (id),
    number INTEGER NOT NULL,
    start INTEGER NOT NULL
);
CREATE TABLE headings (
    document_id INTEGER NOT NULL REFERENCES documents (id),
    text TEXT NOT NULL,
    start INTEGER NOT NULL
);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents (id),
    start INTEGER NOT NULL,
    end INTEGER NOT NULL
);
"""


@dataclass(frozen=True)
class EmbeddingModel:
    """The model that made the vectors, and how many numbers each one has."""

    name: str
    version: str
    dimensions: int


@dataclass(frozen=True)
class Match:
    """A chunk found by a search. A smaller distance is a closer meaning."""

    document: Document
    chunk: Chunk
    distance: float


class Storage(Protocol):
    """What the rest of Zambeel may expect from any storage."""

    def add_document(
        self, document: Document, chunks: list[Chunk], vectors: list[list[float]]
    ) -> None:
        """Save a document with its chunks and one vector per chunk."""

    def find_closest(self, vector: list[float], limit: int = 5) -> list[Match]:
        """Return the chunks closest to this vector, closest first."""

    def close(self) -> None:
        """Close the storage."""


class SqliteStorage:
    """Storage in a single SQLite file, using the sqlite-vec extension."""

    def __init__(self, path: Path, model: EmbeddingModel):
        self.connection = sqlite3.connect(path)
        try:
            self.connection.enable_load_extension(True)
            sqlite_vec.load(self.connection)
            self.connection.enable_load_extension(False)
            self.connection.execute("PRAGMA foreign_keys = ON")

            if self.connection.execute("SELECT 1 FROM sqlite_master").fetchone():
                self._check_info(model)
            else:
                self._create_tables(model)
        except BaseException:
            self.connection.close()
            raise

    def close(self) -> None:
        self.connection.close()

    def add_document(
        self, document: Document, chunks: list[Chunk], vectors: list[list[float]]
    ) -> None:
        # "with" saves everything at the end, or nothing if there is an error.
        with self.connection as db:
            document_id = db.execute(
                "INSERT INTO documents (filename, text) VALUES (?, ?)",
                (document.filename, document.text),
            ).lastrowid
            db.executemany(
                "INSERT INTO pages VALUES (?, ?, ?)",
                [(document_id, page.number, page.start) for page in document.pages],
            )
            db.executemany(
                "INSERT INTO headings VALUES (?, ?, ?)",
                [(document_id, h.text, h.start) for h in document.headings],
            )
            for chunk, vector in zip(chunks, vectors, strict=True):
                chunk_id = db.execute(
                    "INSERT INTO chunks (document_id, start, end) VALUES (?, ?, ?)",
                    (document_id, chunk.start, chunk.end),
                ).lastrowid
                db.execute(
                    "INSERT INTO vectors (rowid, embedding) VALUES (?, ?)",
                    (chunk_id, sqlite_vec.serialize_float32(vector)),
                )

    def find_closest(self, vector: list[float], limit: int = 5) -> list[Match]:
        rows = self.connection.execute(
            """
            SELECT chunks.document_id, chunks.start, chunks.end, closest.distance
            FROM (
                SELECT rowid, distance FROM vectors
                WHERE embedding MATCH ? AND k = ?
            ) AS closest
            JOIN chunks ON chunks.id = closest.rowid
            ORDER BY closest.distance
            """,
            (sqlite_vec.serialize_float32(vector), limit),
        ).fetchall()

        matches = []
        for document_id, start, end, distance in rows:
            document = self._load_document(document_id)
            chunk = Chunk(
                text=document.text[start:end],
                start=start,
                end=end,
                page=document.page_at(start),
                heading=document.heading_at(start),
            )
            matches.append(Match(document, chunk, distance))
        return matches

    def _load_document(self, document_id: int) -> Document:
        db = self.connection
        key = (document_id,)
        filename, text = db.execute(
            "SELECT filename, text FROM documents WHERE id = ?", key
        ).fetchone()
        pages = db.execute(
            "SELECT number, start FROM pages WHERE document_id = ? ORDER BY start", key
        )
        headings = db.execute(
            "SELECT text, start FROM headings WHERE document_id = ? ORDER BY start", key
        )
        return Document(
            filename=filename,
            text=text,
            pages=tuple(Page(*row) for row in pages),
            headings=tuple(Heading(*row) for row in headings),
        )

    def _create_tables(self, model: EmbeddingModel) -> None:
        with self.connection as db:
            db.execute("BEGIN")
            for statement in TABLES.split(";"):
                db.execute(statement)
            db.execute(
                "CREATE VIRTUAL TABLE vectors USING vec0("
                f"embedding float[{int(model.dimensions)}] distance_metric=cosine)"
            )
            db.execute(
                "INSERT INTO info VALUES (?, ?, ?, ?)",
                (SCHEMA_VERSION, model.name, model.version, model.dimensions),
            )

    def _check_info(self, model: EmbeddingModel) -> None:
        version = self.connection.execute("SELECT schema_version FROM info").fetchone()
        if version != (SCHEMA_VERSION,):
            raise ValueError(
                f"the database has schema version {version[0]}, "
                f"but this Zambeel needs version {SCHEMA_VERSION}"
            )
        saved = EmbeddingModel(
            *self.connection.execute(
                "SELECT model_name, model_version, dimensions FROM info"
            ).fetchone()
        )
        if saved != model:
            raise ValueError(f"the database was made with {saved}, not {model}")
