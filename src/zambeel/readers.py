"""Read PDF and DOCX files into documents."""

from collections import Counter
from pathlib import Path

import docx
import pypdfium2
from docx.table import Table
from pypdfium2.raw import FPDFText_GetFontSize

from zambeel.documents import Document, Heading, Page

# A PDF does not mark its headings, so larger text counts as a heading.
HEADING_SIZE = 1.1


def read_document(path: Path) -> Document:
    """Read a file, choosing the reader by its file extension."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        document = read_pdf(path)
    elif suffix == ".docx":
        document = read_docx(path)
    else:
        raise ValueError(f"{path.name}: only PDF and DOCX files are supported")

    if not document.text.strip():
        raise ValueError(f"{path.name}: no text found, it may be a scan")
    return document


def read_pdf(path: Path) -> Document:
    lines = []  # (text, font size, page number)
    with pypdfium2.PdfDocument(path) as pdf:
        for number, page in enumerate(pdf, start=1):
            textpage = page.get_textpage()
            position = 0
            for line in textpage.get_text_range().splitlines(keepends=True):
                size = FPDFText_GetFontSize(textpage, position)
                position += len(line)
                if line.strip():
                    lines.append((line.strip(), size, number))

    # The size used for most characters is the normal text size.
    sizes = Counter()
    for line, size, _ in lines:
        sizes[size] += len(line)
    normal = sizes.most_common(1)[0][0] if sizes else 0

    text, pages, headings = "", [], []
    for line, size, number in lines:
        if not pages or pages[-1].number != number:
            pages.append(Page(number, len(text)))
        if size > normal * HEADING_SIZE:
            headings.append(Heading(line, len(text)))
        text += line + "\n"
    return Document(path.name, text, tuple(pages), tuple(headings))


def read_docx(path: Path) -> Document:
    text, headings = "", []
    for block in docx.Document(str(path)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                text += " | ".join(cell.text.strip() for cell in row.cells) + "\n"
        elif block.text.strip():
            line = block.text.strip()
            if block.style.name.startswith(("Heading", "Title")):
                headings.append(Heading(line, len(text)))
            text += line + "\n"
    return Document(path.name, text, (), tuple(headings))
