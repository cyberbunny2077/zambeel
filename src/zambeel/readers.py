"""Read PDF and DOCX files into documents."""

from collections import Counter
from ctypes import addressof, c_double, c_int, create_string_buffer
from pathlib import Path

import pypdfium2
from pypdfium2.raw import (
    FORMTYPE_NONE,
    FPDF_ANNOT_LINK,
    FPDF_ANNOT_POPUP,
    FPDF_ANNOT_WIDGET,
    FPDF_PAGEOBJ_TEXT,
    FPDFAnnot_GetSubtype,
    FPDFFont_GetBaseFontName,
    FPDFFont_GetIsEmbedded,
    FPDFPage_CloseAnnot,
    FPDFPage_GetAnnot,
    FPDFPage_GetAnnotCount,
    FPDFText_GetCharBox,
    FPDFText_GetCharOrigin,
    FPDFText_GetFontInfo,
    FPDFText_GetFontSize,
    FPDFText_GetTextObject,
    FPDFText_GetUnicode,
    FPDFText_HasUnicodeMapError,
    FPDFText_IsGenerated,
    FPDFText_IsHyphen,
    FPDFTextObj_GetFont,
)

from zambeel.docx_reader import read_docx
from zambeel.documents import (
    UNREADABLE,
    Document,
    Heading,
    Page,
    UnreadableFile,
    mark_unreadable,
)
from zambeel.symbols import is_pdf_symbol_font, translate_pdf_symbol

MAX_FILE_SIZE = 500_000_000
MAX_PAGES = 5_000

# A PDF does not mark its headings, so larger text counts as a heading.
HEADING_SIZE = 1.1

# More dropped symbols than this on one page get a single mark.
MAX_DROPPED_SYMBOLS = 1_000

# Old Word files and password-protected DOCX files both start like this.
OLD_OFFICE_FORMAT = b"\xd0\xcf\x11\xe0"


def read_document(path: Path) -> Document:
    """Read a file, choosing the reader by its file extension."""
    readers = {".pdf": read_pdf, ".docx": read_docx}
    reader = readers.get(path.suffix.lower())
    if reader is None:
        raise UnreadableFile(f"{path.name}: only PDF and DOCX files are supported")
    if path.stat().st_size > MAX_FILE_SIZE:
        raise UnreadableFile(f"{path.name}: the file is too large")

    try:
        document = reader(path)
    except OSError:
        raise
    except Exception as error:
        # A damaged file can make the libraries fail in many different ways.
        reason = explain_failure(path, error)
        raise UnreadableFile(f"{path.name}: {reason}") from error

    if not document.text.replace(UNREADABLE, "").strip():
        reasons = ": ".join(["no text found", *document.warnings])
        raise UnreadableFile(f"{path.name}: {reasons}")
    return document


def explain_failure(path: Path, error: Exception) -> str:
    """Say in simple words why a file could not be read."""
    if isinstance(error, UnreadableFile):
        return str(error)
    with path.open("rb") as file:
        start = file.read(len(OLD_OFFICE_FORMAT))
    if start == OLD_OFFICE_FORMAT:
        return "it is protected by a password, or an old Word file"
    if isinstance(error, pypdfium2.PdfiumError) and "password" in str(error).lower():
        return "it is protected by a password"
    return "it cannot be read, it may be damaged"


def read_pdf(path: Path) -> Document:
    lines = []  # (text, font size, page number)
    empty_pages = []
    unreadable_pages = []
    pages_with_notes = []
    with pypdfium2.PdfDocument(path) as pdf:
        if len(pdf) > MAX_PAGES:
            raise UnreadableFile("it has too many pages")
        has_form = pdf.get_formtype() != FORMTYPE_NONE
        for number, page in enumerate(pdf, start=1):
            page_lines = read_page(page)
            if has_notes(page):
                pages_with_notes.append(str(number))
            page.close()
            lines += [(line, size, number) for line, size in page_lines]
            if not page_lines:
                empty_pages.append(str(number))
            if any(UNREADABLE in line for line, _ in page_lines):
                unreadable_pages.append(str(number))

    # The size used for most characters is the normal text size.
    sizes = Counter()
    for line, size, _ in lines:
        sizes[size] += len(line)
    normal = sizes.most_common(1)[0][0] if sizes else 0

    parts, length, pages, headings = [], 0, [], []
    for line, size, number in lines:
        if not pages or pages[-1].number != number:
            pages.append(Page(number, length))
        if size > normal * HEADING_SIZE and line != UNREADABLE:
            headings.append(Heading(line, length))
        parts.append(line + "\n")
        length += len(line) + 1

    warnings = []
    if empty_pages:
        listed = ", ".join(empty_pages)
        warnings.append(f"pages without text, maybe scans: {listed}")
    if unreadable_pages:
        listed = ", ".join(unreadable_pages)
        warnings.append(
            f"unreadable characters, marked with {UNREADABLE}, on pages: {listed}"
        )
    if pages_with_notes:
        listed = ", ".join(pages_with_notes)
        warnings.append(f"notes or drawings that were not read, on pages: {listed}")
    if has_form:
        warnings.append("contains a form, whose fields were not read")
    return Document(
        filename=path.name,
        text="".join(parts),
        pages=tuple(pages),
        headings=tuple(headings),
        warnings=tuple(warnings),
    )


def read_page(page: pypdfium2.PdfPage) -> list[tuple[str, float]]:
    """Return each line of a page with the font size of its first character."""
    textpage = page.get_textpage()
    marks = place_marks(textpage, find_dropped_symbols(page, textpage))
    lines = []
    line, first = bytearray(), None
    for index in range(textpage.count_chars() + 1):
        for character in marks.get(index, "") + read_character(textpage, index):
            if character == "\n":
                lines.append((line, first))
                line, first = bytearray(), None
            else:
                if first is None:
                    first = index
                # PDFium splits characters such as emoji into two halves, which
                # this encoding joins again.
                line += character.encode("utf-16-le", errors="surrogatepass")
    lines.append((line, first))

    result = []
    for line, first in lines:
        text = mark_unreadable(line.decode("utf-16-le", errors="replace")).strip()
        if text:
            result.append((text, FPDFText_GetFontSize(textpage, first)))
    return result


def read_character(textpage: pypdfium2.PdfTextPage, index: int) -> str:
    """Return a character of a page, or nothing at the end of the page."""
    # Reading each character makes sure that PDFium leaves none out.
    character = chr(FPDFText_GetUnicode(textpage, index))
    if index >= textpage.count_chars() or character == "\r":
        return ""
    if FPDFText_IsHyphen(textpage, index) == 1:
        # A word is split here, at the end of a line.
        return "-\n"
    if character == "\n":
        return character
    is_number = FPDFText_HasUnicodeMapError(textpage, index) == 1
    if is_number:
        # In a font that the PDF includes, the number can mean anything.
        font = FPDFTextObj_GetFont(FPDFText_GetTextObject(textpage, index))
        if FPDFFont_GetIsEmbedded(font) != 0:
            return UNREADABLE
    name = create_string_buffer(200)
    FPDFText_GetFontInfo(textpage, index, name, len(name), c_int())
    return translate_pdf_symbol(
        character, name.value.decode(errors="replace"), is_number
    )


def find_dropped_symbols(
    page: pypdfium2.PdfPage, textpage: pypdfium2.PdfTextPage
) -> list[tuple[float, float]]:
    """Return the positions of symbols that PDFium has left out.

    This happens if the PDF does not include the font. In other fonts, a space
    at the end of a line looks the same, so only symbol fonts are checked.
    """
    symbols = []
    for item in page.get_objects(filter=[FPDF_PAGEOBJ_TEXT]):
        name = create_string_buffer(200)
        FPDFFont_GetBaseFontName(FPDFTextObj_GetFont(item), name, len(name))
        if is_pdf_symbol_font(name.value.decode(errors="replace")):
            symbols.append(item)
    if not symbols:
        return []

    found = {
        addressof(owner.contents)
        for index in range(textpage.count_chars())
        if (owner := FPDFText_GetTextObject(textpage, index))
    }
    positions = []
    for item in symbols:
        if addressof(item.raw.contents) not in found:
            left, bottom, right, top = item.get_bounds()
            # Text printed twice is left out too, but it has a size.
            if left == right or bottom == top:
                positions.append(find_position(item))
    return positions


def find_position(item: pypdfium2.PdfObject) -> tuple[float, float]:
    """Return where an object is on the page."""
    matrix = item.get_matrix()
    x, y = matrix.e, matrix.f
    # An object can be inside a group, which has its own position.
    group = item.container
    while group:
        matrix = group.get_matrix()
        x, y = (
            matrix.a * x + matrix.c * y + matrix.e,
            matrix.b * x + matrix.d * y + matrix.f,
        )
        group = group.container
    return x, y


def place_marks(
    textpage: pypdfium2.PdfTextPage, positions: list[tuple[float, float]]
) -> dict[int, str]:
    """Return the marks to add, by the index of the character after them."""
    if not positions:
        return {}

    count = textpage.count_chars()
    if len(positions) > MAX_DROPPED_SYMBOLS:
        return {count: f"\n{UNREADABLE}\n"}

    characters = []  # (index, distance from the left, height, largest distance)
    left, base = c_double(), c_double()
    for index in range(count):
        # PDFium adds some spaces and line breaks, which have no real position.
        if FPDFText_IsGenerated(textpage, index) != 1:
            FPDFText_GetCharOrigin(textpage, index, left, base)
            reach = FPDFText_GetFontSize(textpage, index) / 2
            characters.append((index, left.value, base.value, reach))

    marks = {}
    for x, y in sorted(positions, key=lambda position: (-position[1], position[0])):
        same_line = [
            (left, index)
            for index, left, base, reach in characters
            if abs(base - y) < reach
        ]
        # An emoji has two halves in the same place. Of these, `max` takes the
        # last one and `min` the first, so that a mark never separates them.
        before = max((c for c in same_line if c[0] < x), default=None)
        after = min((c for c in same_line if c[0] >= x), default=None)
        # The mark belongs to the closest text, which can be in another column.
        if after and (
            not before or after[0] - x <= x - get_right(textpage, before[1])
        ):
            place, mark = after[1], f"{UNREADABLE} "
        elif before:
            place, mark = before[1] + 1, f" {UNREADABLE}"
        else:
            below = [index for index, _, base, _ in characters if base < y]
            place, mark = min(below, default=count), f"\n{UNREADABLE}\n"
        marks[place] = marks.get(place, "") + mark
    return marks


def get_right(textpage: pypdfium2.PdfTextPage, index: int) -> float:
    """Return where a character ends on its right side."""
    left, right, bottom, top = c_double(), c_double(), c_double(), c_double()
    FPDFText_GetCharBox(textpage, index, left, right, bottom, top)
    return right.value


def has_notes(page: pypdfium2.PdfPage) -> bool:
    """Say if something was added on top of a page, such as typed notes."""
    # Links have no text of their own, and forms have their own warning.
    expected = (FPDF_ANNOT_LINK, FPDF_ANNOT_POPUP, FPDF_ANNOT_WIDGET)
    for index in range(FPDFPage_GetAnnotCount(page)):
        note = FPDFPage_GetAnnot(page, index)
        if note:
            kind = FPDFAnnot_GetSubtype(note)
            FPDFPage_CloseAnnot(note)
            if kind not in expected:
                return True
    return False
