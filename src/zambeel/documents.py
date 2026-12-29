"""The common form that every imported document is turned into."""

import re
import unicodedata
from dataclasses import dataclass, field

# This character shows where the original has something that cannot be read.
UNREADABLE = "\ufffd"


class UnreadableFile(ValueError):
    """A file cannot be imported. The message tells the user why."""


@dataclass(frozen=True)
class Page:
    number: int
    start: int


@dataclass(frozen=True)
class Heading:
    text: str
    start: int


@dataclass(frozen=True)
class Document:
    """A document's text, and where its pages and headings start in it."""

    filename: str
    text: str
    pages: tuple[Page, ...]
    headings: tuple[Heading, ...]
    # Notes for the user about the import. They are not part of the document.
    warnings: tuple[str, ...] = field(default=(), compare=False)

    def page_at(self, offset: int) -> int | None:
        """Return the page number at this offset, or None without pages."""
        started = [page for page in self.pages if page.start <= offset]
        return started[-1].number if started else None

    def heading_at(self, offset: int) -> str | None:
        """Return the closest heading above this offset, if there is one."""
        started = [h for h in self.headings if h.start <= offset]
        return started[-1].text if started else None


def mark_unreadable(text: str) -> str:
    """Replace characters without a known meaning by one mark per group."""
    marked = "".join(
        UNREADABLE
        # Control, private, unassigned and half characters have no meaning.
        if unicodedata.category(character) in ("Cc", "Co", "Cn", "Cs")
        and character not in "\t\n"
        else character
        for character in text
    )
    return re.sub(f"{UNREADABLE}+", UNREADABLE, marked)
