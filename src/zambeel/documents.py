"""The common form that every imported document is turned into."""

from dataclasses import dataclass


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

    def page_at(self, offset: int) -> int | None:
        """Return the page number at this offset, or None without pages."""
        started = [page for page in self.pages if page.start <= offset]
        return started[-1].number if started else None

    def heading_at(self, offset: int) -> str | None:
        """Return the closest heading above this offset, if there is one."""
        started = [h for h in self.headings if h.start <= offset]
        return started[-1].text if started else None
