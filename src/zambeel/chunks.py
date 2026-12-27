"""Split documents into overlapping chunks for search."""

from dataclasses import dataclass

from zambeel.documents import Document


@dataclass(frozen=True)
class Chunk:
    """A piece of a document. Page and heading are those where it starts."""

    text: str
    start: int
    end: int
    page: int | None
    heading: str | None


def split_document(
    document: Document, size: int = 800, overlap: int = 150
) -> list[Chunk]:
    """Split a document into chunks of at most `size` characters."""
    if not 0 < overlap < size // 2:
        raise ValueError("overlap must be above 0 and below half the size")

    text = document.text
    chunks = []
    start = end = 0
    while end < len(text):
        if chunks:
            start = find_start(text, end - overlap, end)
        end = find_end(text, start, size)
        chunks.append(
            Chunk(
                text=text[start:end],
                start=start,
                end=end,
                page=document.page_at(start),
                heading=document.heading_at(start),
            )
        )
    return chunks


def find_end(text: str, start: int, size: int) -> int:
    """Return where to end a chunk: after a line, or else after a word."""
    limit = start + size
    if limit >= len(text):
        return len(text)

    # Looking only in the second half keeps chunks from becoming tiny.
    middle = start + size // 2
    for separator in ("\n", " "):
        position = text.rfind(separator, middle, limit)
        if position != -1:
            return position + 1
    return limit


def find_start(text: str, earliest: int, end: int) -> int:
    """Return the first start of a word between these two positions."""
    for position in range(earliest, end):
        if text[position - 1].isspace() and not text[position].isspace():
            return position
    return earliest
