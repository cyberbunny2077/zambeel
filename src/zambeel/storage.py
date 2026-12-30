"""Save documents, chunks and vectors, and find the closest chunks."""

import os
import sqlite3
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

import sqlite_vec

from zambeel.chunks import Chunk
from zambeel.documents import Document, Heading, Page

# Increase this whenever the tables below change, or the text that the vectors
# are made from (see "add_context" in importer.py).
SCHEMA_VERSION = 3
# How long to wait if another import is saving at the same moment.
WAIT_SECONDS = 30
# SQLite files can carry a number that says which program they belong to.
APPLICATION_ID = int.from_bytes(b"ZMBL")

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
    text TEXT NOT NULL,
    fingerprint TEXT NOT NULL UNIQUE
);
-- The same content can be in several places, such as the folders 2024 and 2025.
CREATE TABLE originals (
    document_id INTEGER NOT NULL REFERENCES documents (id),
    -- The path is stored as bytes, because it is not always valid text.
    path BLOB NOT NULL,
    modified REAL NOT NULL,
    PRIMARY KEY (document_id, path)
);
CREATE TABLE warnings (
    document_id INTEGER NOT NULL REFERENCES documents (id),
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
class Original:
    """The file that a document was read from."""

    path: Path
    # Files with the same content have the same fingerprint.
    fingerprint: str
    # When the file was last changed, in seconds since 1970.
    modified: float


@dataclass(frozen=True)
class Match:
    """A chunk found by a search. A smaller distance is a closer meaning."""

    document: Document
    chunk: Chunk
    distance: float
    # Every place where the document was found, the latest change first.
    originals: tuple[Original, ...]


class Storage(Protocol):
    """What the rest of Zambeel may expect from any storage."""

    def save_document(
        self,
        document: Document,
        chunks: list[Chunk],
        vectors: list[list[float]],
        originals: list[Original],
    ) -> list[Path]:
        """Save a document with its chunks and one vector per chunk.

        A file has several originals if it was opened through a link. If the
        same content is stored, replace it. The places where it was found
        before are kept and returned.
        """

    def find_namesakes(self, originals: list[Original]) -> list[Original]:
        """Return the files with the same name, but with other content."""

    def find_closest(self, vector: list[float], limit: int = 5) -> list[Match]:
        """Return the chunks closest to this vector, closest first."""

    def close(self) -> None:
        """Close the storage."""


class SqliteStorage:
    """Storage in a single SQLite file, using the sqlite-vec extension."""

    def __init__(self, path: Path, model: EmbeddingModel):
        self.connection = sqlite3.connect(path, timeout=WAIT_SECONDS)
        self.path = path
        try:
            self.connection.enable_load_extension(True)
            sqlite_vec.load(self.connection)
            self.connection.enable_load_extension(False)
            self.connection.execute("PRAGMA foreign_keys = ON")

            if not self._has_tables():
                self._create_tables(model)
            self._check_info(model)
        except BaseException:
            self.connection.close()
            raise

    def close(self) -> None:
        self.connection.close()

    def save_document(
        self,
        document: Document,
        chunks: list[Chunk],
        vectors: list[list[float]],
        originals: list[Original],
    ) -> list[Path]:
        # "with" saves everything at the end, or nothing if there is an error.
        with self.connection as db:
            db.execute("BEGIN IMMEDIATE")
            fingerprint = originals[0].fingerprint
            places = self._delete_document(fingerprint)
            earlier_places = [Path(os.fsdecode(path)) for path in places]
            for original in originals:
                # Windows sees "Rent.pdf" and "rent.pdf" as the same path, and
                # so does Python there. Keep only the new way to write it.
                for place in list(places):
                    if Path(os.fsdecode(place)) == original.path:
                        del places[place]
                places[os.fsencode(original.path)] = original.modified
            document_id = db.execute(
                "INSERT INTO documents (filename, text, fingerprint) VALUES (?, ?, ?)",
                (document.filename, document.text, fingerprint),
            ).lastrowid
            db.executemany(
                "INSERT INTO originals VALUES (?, ?, ?)",
                [(document_id, *place) for place in places.items()],
            )
            db.executemany(
                "INSERT INTO warnings VALUES (?, ?)",
                [(document_id, warning) for warning in document.warnings],
            )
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
        return earlier_places

    def find_namesakes(self, originals: list[Original]) -> list[Original]:
        rows = self.connection.execute(
            """
            SELECT originals.path, documents.fingerprint, originals.modified
            FROM documents JOIN originals ON originals.document_id = documents.id
            WHERE documents.fingerprint != ?
            ORDER BY originals.modified DESC
            """,
            (originals[0].fingerprint,),
        )
        others = [Original(Path(os.fsdecode(path)), *rest) for path, *rest in rows]
        names = {simplify(original.path.name) for original in originals}
        return [other for other in others if simplify(other.path.name) in names]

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
        # Several chunks can come from one document, so load each only once.
        loaded = {}
        for document_id, start, end, distance in rows:
            if document_id not in loaded:
                loaded[document_id] = (
                    self._load_document(document_id),
                    self._load_originals(document_id),
                )
            document, originals = loaded[document_id]
            chunk = Chunk(
                text=document.text[start:end],
                start=start,
                end=end,
                page=document.page_at(start),
                heading=document.heading_at(start),
            )
            matches.append(Match(document, chunk, distance, originals))
        return matches

    def _delete_document(self, fingerprint: str) -> dict[bytes, float]:
        """Delete a document, and return the places where it was found.

        The caller saves the change. Without such a document, return nothing.
        """
        db = self.connection
        key = db.execute(
            "SELECT id FROM documents WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        if key is None:
            return {}
        places = db.execute(
            "SELECT path, modified FROM originals WHERE document_id = ?", key
        )
        places = dict(places.fetchall())
        chunks = db.execute("SELECT id FROM chunks WHERE document_id = ?", key)
        db.executemany("DELETE FROM vectors WHERE rowid = ?", chunks.fetchall())
        for table in ("chunks", "headings", "originals", "pages", "warnings"):
            db.execute(f"DELETE FROM {table} WHERE document_id = ?", key)
        db.execute("DELETE FROM documents WHERE id = ?", key)
        return places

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
        warnings = db.execute(
            "SELECT text FROM warnings WHERE document_id = ? ORDER BY rowid", key
        )
        return Document(
            filename=filename,
            text=text,
            pages=tuple(Page(*row) for row in pages),
            headings=tuple(Heading(*row) for row in headings),
            warnings=tuple(text for (text,) in warnings),
        )

    def _load_originals(self, document_id: int) -> tuple[Original, ...]:
        rows = self.connection.execute(
            """
            SELECT originals.path, documents.fingerprint, originals.modified
            FROM documents JOIN originals ON originals.document_id = documents.id
            WHERE documents.id = ?
            ORDER BY originals.modified DESC, originals.path
            """,
            (document_id,),
        )
        return tuple(Original(Path(os.fsdecode(path)), *rest) for path, *rest in rows)

    def _has_tables(self) -> bool:
        """Say if the database is already set up. Refuse files of other programs."""
        message = f"{self.path} is not a Zambeel database"
        try:
            tables = self.connection.execute("SELECT 1 FROM sqlite_master").fetchone()
            (owner,) = self.connection.execute("PRAGMA application_id").fetchone()
        except sqlite3.DatabaseError as error:
            if error.sqlite_errorcode == sqlite3.SQLITE_NOTADB:
                raise ValueError(message) from error
            raise
        if tables and owner != APPLICATION_ID:
            raise ValueError(message)
        return tables is not None

    def _create_tables(self, model: EmbeddingModel) -> None:
        with self.connection as db:
            db.execute("BEGIN IMMEDIATE")
            if self._has_tables():
                # Another import has created them in the meantime.
                return
            db.execute(f"PRAGMA application_id = {APPLICATION_ID}")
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
        (version,) = self.connection.execute(
            "SELECT schema_version FROM info"
        ).fetchone()
        if version > SCHEMA_VERSION:
            raise ValueError(
                "the database was made by a newer Zambeel (schema version "
                f"{version}, not {SCHEMA_VERSION}), so update Zambeel to use it"
            )
        if version < SCHEMA_VERSION:
            raise ValueError(
                "the database was made by an older Zambeel (schema version "
                f"{version}, not {SCHEMA_VERSION}), so nothing was changed. Move "
                f"{self.path} to another place and import your documents again. Do "
                "not delete the old database: it still contains the text of your "
                "documents."
            )
        saved = EmbeddingModel(
            *self.connection.execute(
                "SELECT model_name, model_version, dimensions FROM info"
            ).fetchone()
        )
        if saved != model:
            raise ValueError(
                f"the stored documents were made with {describe(saved)}, but "
                f"{describe(model)} is in use now. Mixing them would give wrong "
                "answers, so nothing was changed. Keep the old one if you can. "
                f"To use the new one, move {self.path} to another place and import "
                "your documents again. This can take a while. Do not delete the old "
                "database: it still contains the text of your documents."
            )


def simplify(filename: str) -> str:
    """Return the same text for names that people see as the same.

    Windows sees no difference between "scan.pdf" and "SCAN.PDF". An "ü" can be
    stored as one character or as "u" with two dots, which is common on a Mac.
    """
    return unicodedata.normalize("NFC", filename).casefold()


def format_date(seconds: float) -> str:
    try:
        return datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M")
    except (OSError, OverflowError, ValueError):
        # A file can have an impossible date.
        return "on an unknown date"


def describe(model: EmbeddingModel) -> str:
    return f"the model {model.name} (version {model.version[:12]})"
