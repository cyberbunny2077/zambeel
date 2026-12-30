"""Import a file: read it, split it, create its vectors and store it all."""

import hashlib
import os
import re
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path

from zambeel.chunks import Chunk, split_document
from zambeel.documents import UNREADABLE, Document
from zambeel.embeddings import Embedder
from zambeel.readers import MAX_FILE_SIZE, read_document
from zambeel.storage import Original, SqliteStorage

# Linux allows filenames that are not valid text. Python shows such parts as
# these characters, which cannot be saved or printed.
INVALID_TEXT = re.compile("[\ud800-\udfff]+")
# Enough for a title. More would hide the meaning of the passage itself.
MAX_TITLE_LENGTH = 200


@dataclass(frozen=True)
class ImportResult:
    document: Document
    chunk_count: int
    # Where the file is. If it was opened through a link, the real file comes
    # first, and then the link.
    paths: list[Path]
    # Where the same content was found before. If there are any, its stored
    # text is now replaced.
    earlier_places: list[Path]
    # Stored files with the same name but other content. They are kept.
    namesakes: list[Original]


def import_file(
    path: Path, create_embedder: Callable[[], Embedder], database: Path
) -> ImportResult:
    """Import a file into the database. If anything fails, nothing changes there.

    A file with other content is always another document, whatever its name.
    """
    paths = find_paths(path)
    # Read the real file, because a link can have a name without ".pdf".
    file = paths[0]
    fingerprint = find_fingerprint(file)
    document = read_document(file)
    if find_fingerprint(file) != fingerprint:
        raise RuntimeError(f"{file.name}: the file changed while it was being read")
    modified = file.stat().st_mtime
    originals = [Original(place, fingerprint, modified) for place in paths]
    document = replace(
        document, filename=INVALID_TEXT.sub(UNREADABLE, file.name)
    )
    chunks = split_document(document)

    # Only now, so that a wrong file is reported even if Ollama is not running.
    embedder = create_embedder()
    make_private(database)
    with closing(SqliteStorage(database, embedder.model)) as storage:
        vectors = embedder.embed([add_context(document, chunk) for chunk in chunks])
        # Saving comes last, so that an error always means nothing was saved.
        namesakes = storage.find_namesakes(originals)
        earlier_places = storage.save_document(document, chunks, vectors, originals)
    return ImportResult(document, len(chunks), paths, earlier_places, namesakes)


def add_context(document: Document, chunk: Chunk) -> str:
    """Return the text that the vector of a chunk is made from.

    A passage such as "The loan lasts 14 days" does not say that it is from 2024,
    but the name or the title of the file often does. The stored text and quotes
    stay as they are.
    """
    title = document.headings[0].text if document.headings else ""
    return f"{document.filename}\n{title[:MAX_TITLE_LENGTH]}\n\n{chunk.text}"


def find_paths(path: Path) -> list[Path]:
    """Return the real path of a file, and the path of the link to it, if any.

    A link in the folder 2025 to a file in 2024 is a fact about both folders.
    """
    real = path.resolve()
    # The same path without "..", so that a detour is not stored as a place.
    given = Path(os.path.abspath(path))
    # Windows also has short names and drive letters for the same path. They say
    # nothing about the file, so only real links count.
    has_link = any(
        place.is_symlink() or place.is_junction() for place in (given, *given.parents)
    )
    # After a link to a folder, ".." can mean another folder than it seems.
    if not has_link or given == real or given.resolve() != real:
        return [real]
    return [real, given]


def find_fingerprint(path: Path) -> str:
    """Return a code that is the same for all files with the same content."""
    if path.stat().st_size > MAX_FILE_SIZE:
        # The reader refuses such a file and explains why.
        return ""
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def make_private(database: Path) -> None:
    """Create the database file and its folder for this user only.

    On Windows, the folder of the user's account is already private.
    """
    database.parent.mkdir(parents=True, exist_ok=True)
    database.parent.chmod(0o700)
    database.touch(mode=0o600)
    database.chmod(0o600)
