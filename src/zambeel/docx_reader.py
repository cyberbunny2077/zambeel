"""Read DOCX files, including the parts that python-docx leaves out."""

from collections.abc import Iterator
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import qn

from zambeel.documents import (
    UNREADABLE,
    Document,
    Heading,
    UnreadableFile,
    mark_unreadable,
)
from zambeel.symbols import translate_symbols

MEGABYTE = 1_000_000
BLOCK_SIZE = MEGABYTE
MAX_UNPACKED_SIZE = 1_000 * MEGABYTE
# Text needs far more memory once it is read, so it has a lower limit.
MAX_UNPACKED_TEXT_SIZE = 50 * MEGABYTE
# How many styles can be based on each other.
MAX_LINKED_STYLES = 50
# How PNG, JPEG, GIF, EMF and TIFF pictures start. Text never starts like this.
PICTURE_STARTS = (b"\x89PNG", b"\xff\xd8", b"GIF8", b"\x01\0\0\0", b"II*\0", b"MM\0*")

RUN = qn("w:r")
PARAGRAPH, TABLE, ROW, CELL = qn("w:p"), qn("w:tbl"), qn("w:tr"), qn("w:tc")
TEXT_BOX = qn("w:txbxContent")
MATH = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MATH_TEXT = f"{MATH}t"
FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"

NOTE_KINDS = {
    qn("w:footnoteReference"): "footnotes",
    qn("w:endnoteReference"): "endnotes",
}
CHARACTERS = {
    qn("w:tab"): "\t",
    qn("w:ptab"): "\t",
    qn("w:br"): "\n",
    qn("w:cr"): "\n",
    qn("w:noBreakHyphen"): "-",
}
# If a document contains one of these, the user gets the warning.
WARNINGS = {
    "contains tracked changes, read as if all were accepted": [
        qn("w:ins"),
        qn("w:del"),
        qn("w:moveFrom"),
        qn("w:moveTo"),
        qn("w:cellIns"),
        qn("w:cellDel"),
    ],
    "contains automatic numbers or bullets that were not read": [qn("w:numPr")],
    "contains comments that were not read": [qn("w:commentReference")],
    "contains an embedded document that was not read": [qn("w:altChunk")],
    "contains old selection lists or formulas that may be incomplete": [
        qn("w:ddList"),
        f"{MATH}oMath",
    ],
}
# Deleted text, settings, and second copies of text boxes for old programs.
SKIPPED = {
    qn("w:del"),
    qn("w:moveFrom"),
    qn("w:pPr"),
    qn("w:rPr"),
    qn("w:sdtPr"),
    qn("w:tblPr"),
    qn("w:trPr"),
    qn("w:tcPr"),
    FALLBACK,
}


def read_docx(path: Path) -> Document:
    file = docx.Document(unpack_safely(path))
    parts = load_parts(file)

    notes = {
        (kind, note.get(qn("w:id"))): note
        for kind in NOTE_KINDS.values()
        for root in parts[kind]
        for note in root
    }
    styles = Styles(file.styles.element.style_lst)
    body = TextCollector(styles, notes)

    # Headers and footers come first, so that they get no wrong heading.
    seen = set()
    for root in parts["header"] + parts["footer"]:
        collector = TextCollector(styles, notes)
        collector.read_blocks(root)
        lines = tuple(collector.lines)
        if lines not in seen:
            seen.add(lines)
            for line in lines:
                body.add_line(line)
    body.read_blocks(file.element.body)

    # Numbers can also come from a style, such as a numbered heading.
    roots = [file.element, *(root for group in parts.values() for root in group)]
    roots += styles.used.values()
    warnings = [
        warning
        for warning, tags in WARNINGS.items()
        if any(next(root.iter(*tags), None) is not None for root in roots)
    ]
    if styles.too_many_parents:
        warnings.append("contains too many linked styles, some were ignored")
    text = "".join(line + "\n" for line in body.lines)
    if UNREADABLE in text:
        warnings.append(f"contains unreadable characters, marked with {UNREADABLE}")
    return Document(
        filename=path.name,
        text=text,
        pages=(),
        headings=tuple(body.headings),
        warnings=tuple(warnings),
    )


def unpack_safely(path: Path) -> BytesIO:
    """Copy a DOCX file into memory, without its pictures.

    A small file can unpack to an enormous size. Reading it in blocks makes it
    possible to stop in time, even if the file lies about its size.
    """
    size = text_size = 0
    copy = BytesIO()
    with ZipFile(path) as source, ZipFile(copy, "w") as target:
        for name in dict.fromkeys(source.namelist()):
            entry = source.getinfo(name)
            if entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED):
                raise UnreadableFile("it is compressed in an unusual way")
            size += entry.file_size
            content = bytearray()
            with source.open(name) as file:
                while block := file.read(BLOCK_SIZE):
                    if not content and block.startswith(PICTURE_STARTS):
                        break
                    content += block
                    text_size += len(block)
                    if text_size > MAX_UNPACKED_TEXT_SIZE:
                        raise UnreadableFile("it is too large when unpacked")
            if size > MAX_UNPACKED_SIZE:
                raise UnreadableFile("it is too large when unpacked")
            target.writestr(name, bytes(content))
    copy.seek(0)
    return copy


def load_parts(file) -> dict[str, list]:
    """Return the content of the headers, footers and notes."""
    parts = {"header": [], "footer": [], "footnotes": [], "endnotes": []}
    loaded = set()
    for relation in file.part.rels.values():
        kind = relation.reltype.rsplit("/", 1)[-1]
        if kind not in parts or relation.is_external:
            continue
        # A harmful file could list the same part thousands of times.
        part = relation.target_part
        if part.partname not in loaded:
            loaded.add(part.partname)
            parts[kind].append(parse_xml(part.blob))
    return parts


class Styles:
    """The styles of a document. A style can be based on another one."""

    def __init__(self, styles: list):
        self.by_id = {style.styleId: style for style in styles}
        self.used = {}
        self.too_many_parents = False
        self.parents = {}
        self.fonts = {}

    def with_parents(self, style_id: str | None) -> list:
        """Return a style, and all styles that it is based on."""
        if style_id in self.parents:
            return self.parents[style_id]

        styles = []
        style = self.by_id.get(style_id)
        # A damaged file could contain styles that are based on each other.
        while style is not None and style not in styles:
            if len(styles) == MAX_LINKED_STYLES:
                self.too_many_parents = True
                break
            styles.append(style)
            based_on = style.find(qn("w:basedOn"))
            parent = None if based_on is None else based_on.get(qn("w:val"))
            style = self.by_id.get(parent)
        self.parents[style_id] = styles
        return styles

    def find_fonts(self, own_style: str | None, style_id: str | None) -> tuple:
        """Return the fonts of a run's own style and its paragraph's style."""
        key = (own_style, style_id)
        if key not in self.fonts:
            styles = self.with_parents(own_style) + self.with_parents(style_id)
            self.fonts[key] = get_font(styles, "ascii"), get_font(styles, "hAnsi")
        return self.fonts[key]


class TextCollector:
    """Collects the lines and headings of one part of a document."""

    def __init__(self, styles: Styles, notes: dict):
        self.styles = styles
        self.notes = notes
        self.lines = []
        self.headings = []
        self.length = 0

    def add_line(self, line: str) -> None:
        self.lines.append(line)
        self.length += len(line) + 1

    def read_blocks(self, element) -> None:
        """Read all paragraphs and tables inside this element."""
        for child in find_all(element, {PARAGRAPH, TABLE}):
            if child.tag == PARAGRAPH:
                self.read_paragraph(child)
            else:
                self.read_table(child)

    def read_paragraph(self, paragraph) -> None:
        extras = []
        style_id = get_style(paragraph, "w:pPr", "w:pStyle")
        pieces = self.read_text(paragraph, extras, style_id)
        text = mark_unreadable("".join(pieces)).strip()
        if text:
            if self.is_heading(style_id):
                self.headings.append(Heading(" ".join(text.split()), self.length))
            self.add_line(text)
        # Text boxes and notes follow the paragraph that they belong to.
        for extra in extras:
            self.read_blocks(extra)

    def read_text(
        self, element, extras: list, style_id: str | None, fonts: tuple = (None, None)
    ) -> Iterator[str]:
        """Read the text of a paragraph, piece by piece.

        `fonts` holds the font for basic letters and the one for all others.
        """
        for child in element:
            if child.tag in SKIPPED:
                continue
            if child.tag in (qn("w:t"), MATH_TEXT):
                yield translate_text(child.text or "", *fonts)
            elif child.tag == RUN:
                fonts_here = self.find_fonts(child, style_id)
                yield from self.read_text(child, extras, style_id, fonts_here)
            elif child.tag in CHARACTERS:
                yield CHARACTERS[child.tag]
            elif child.tag == qn("w:sym"):
                yield read_symbol(child)
            elif child.tag == qn("w:checkBox"):
                yield read_checkbox(child)
            elif child.tag == TEXT_BOX:
                extras.append(child)
            elif child.tag in NOTE_KINDS:
                # Taking the note out means that it cannot be read twice.
                key = (NOTE_KINDS[child.tag], child.get(qn("w:id")))
                note = self.notes.pop(key, None)
                if note is not None:
                    extras.append(note)
            else:
                yield from self.read_text(child, extras, style_id, fonts)

    def is_heading(self, style_id: str | None) -> bool:
        styles = self.styles.with_parents(style_id)
        # A numbered paragraph can have its numbering from any of these.
        self.styles.used.update((style.styleId, style) for style in styles)
        name = styles[0].name_val or "" if styles else ""
        return name.lower().startswith(("heading", "title"))

    def find_fonts(self, run, style_id: str | None) -> tuple:
        """Return the fonts of a run, from itself or from its styles."""
        own_style = get_style(run, "w:rPr", "w:rStyle")
        basic, other = self.styles.find_fonts(own_style, style_id)
        return get_font([run], "ascii") or basic, get_font([run], "hAnsi") or other

    def read_table(self, table) -> None:
        for row in find_all(table, {ROW}):
            if row.find(f"{qn('w:trPr')}/{qn('w:del')}") is not None:
                continue
            cells = [
                cell
                for cell in find_all(row, {CELL})
                if cell.find(f"{qn('w:tcPr')}/{qn('w:cellDel')}") is None
            ]
            if len(cells) == 1:
                # Such tables are often only a frame around normal text.
                self.read_blocks(cells[0])
                continue
            texts = [self.read_cell(cell) for cell in cells]
            if any(texts):
                self.add_line(" | ".join(texts))

    def read_cell(self, cell) -> str:
        collector = TextCollector(self.styles, self.notes)
        collector.read_blocks(cell)
        return " ".join(" ".join(collector.lines).split())


def get_style(element, settings: str, name: str) -> str | None:
    """Return the identifier of the style of a paragraph or run."""
    style = element.find(f"{qn(settings)}/{qn(name)}")
    return None if style is None else style.get(qn("w:val"))


def get_font(elements: list, kind: str) -> str | None:
    """Return the first font that is set in these runs or styles."""
    for element in elements:
        fonts = element.find(f"{qn('w:rPr')}/{qn('w:rFonts')}")
        if fonts is not None:
            # A font of the document's theme counts before a named one.
            theme = fonts.get(qn(f"w:{kind}Theme"))
            font = theme or fonts.get(qn(f"w:{kind}"))
            if font:
                return font
    return None


def translate_text(text: str, basic_font: str | None, other_font: str | None) -> str:
    """Translate symbols. Word has separate fonts for basic letters and others."""
    if basic_font == other_font:
        return translate_symbols(text, basic_font)
    return "".join(
        translate_symbols(character, basic_font if character < "\x80" else other_font)
        for character in text
    )


def read_symbol(symbol) -> str:
    try:
        character = chr(int(symbol.get(qn("w:char"), ""), 16))
    except (ValueError, OverflowError):
        return UNREADABLE
    return translate_symbols(character, symbol.get(qn("w:font")))


def read_checkbox(box) -> str:
    """Read a checkbox of an old Word form."""
    state = box.find(qn("w:checked"))
    if state is None:
        state = box.find(qn("w:default"))
    if state is None or state.get(qn("w:val")) in ("0", "false", "off"):
        return "☐"
    return "☒"


def find_all(element, tags: set[str]) -> Iterator:
    """Find these elements at the top level, also inside wrappers.

    Wrappers are, for example, form fields and tracked insertions.
    """
    for child in element:
        if child.tag in tags:
            yield child
        elif child.tag not in SKIPPED:
            yield from find_all(child, tags)
