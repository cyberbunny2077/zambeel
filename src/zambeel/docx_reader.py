"""Read DOCX files, including the parts that python-docx leaves out."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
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
from zambeel.links import (
    LINK_ID,
    add_place,
    load_addresses,
    read_command,
    show_address,
)
from zambeel.numbering import Label, ListCounter, ListRules, get_font, is_on
from zambeel.symbols import DECORATION, translate_symbols
from zambeel.unread import (
    DRAWING_DETAILS,
    DRAWINGS,
    OLD_SHAPE,
    PART_DETAILS,
    find_unread_parts,
)

MEGABYTE = 1_000_000
BLOCK_SIZE = MEGABYTE
MAX_UNPACKED_SIZE = 1_000 * MEGABYTE
# Text needs far more memory once it is read, so it has a lower limit.
MAX_UNPACKED_TEXT_SIZE = 50 * MEGABYTE
# List numbers are not part of the file, so they can make its text much longer.
MAX_TEXT_LENGTH = 50_000_000
# How many styles can be based on each other.
MAX_LINKED_STYLES = 50
# How much text of a link is compared with its address: pieces, and characters.
MAX_LINK_PIECES = 100
MAX_LINK_TEXT = 2_000
# How PNG, JPEG, GIF, EMF and TIFF pictures start. Text never starts like this.
PICTURE_STARTS = (b"\x89PNG", b"\xff\xd8", b"GIF8", b"\x01\0\0\0", b"II*\0", b"MM\0*")

RUN = qn("w:r")
PARAGRAPH, TABLE, ROW, CELL = qn("w:p"), qn("w:tbl"), qn("w:tr"), qn("w:tc")
TEXT_BOX = qn("w:txbxContent")
# These can be between two parts of a link, and show nothing.
INVISIBLE = {qn("w:bookmarkStart"), qn("w:bookmarkEnd"), qn("w:proofErr")}
MATH = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MATH_TEXT = f"{MATH}t"
# Shapes pasted from PowerPoint or Excel store their text in another way.
DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
SHAPE_TEXT = f"{DRAWING}txBody"
SHAPE_PARAGRAPH = f"{DRAWING}p"
SHAPE_LINK = f"{DRAWING}hlinkClick"
# A sign that stands alone, such as "à", and not a letter in "Kündigung". Signs
# such as "§" are left out, because they also stand alone in normal text.
LONE_SIGN = re.compile(
    r"(?<![^\W\d_])[\xa8\xc0-\xd6\xd8-\xf6\xf8-\xff](?![^\W\d_])|[\uf000-\uf0ff]"
)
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
    parts, addresses = load_parts(file)

    notes = {
        (kind, note.get(qn("w:id"))): note
        for kind in NOTE_KINDS.values()
        for root in parts[kind]
        for note in root
    }
    styles = Styles(file.styles.element.style_lst)
    rules = ListRules(parts.pop("numbering"), styles)
    shared = Shared(styles, notes, addresses)
    body = TextCollector(shared, ListCounter(rules))

    # Headers and footers come first, so that they get no wrong heading.
    seen = set()
    for root in parts["header"] + parts["footer"]:
        # Each one counts from the start, so that equal ones stay equal.
        collector = TextCollector(shared, ListCounter(rules))
        collector.read_blocks(root)
        lines = tuple(collector.lines)
        if lines not in seen:
            seen.add(lines)
            for line in lines:
                body.add_line(line)
    body.read_blocks(file.element.body)

    roots = [file.element, *(root for group in parts.values() for root in group)]
    warnings = [
        warning
        for warning, tags in WARNINGS.items()
        if any(next(root.iter(*tags), None) is not None for root in roots)
    ]
    warnings += find_unread_parts(roots, is_skipped)
    if shared.open_commands:
        warnings.append("contains damaged fields, so addresses of links may be missing")
    if any(has_number_fields(root) for root in roots):
        warnings.append("contains numbers from old Word fields that were not read")
    if styles.too_many_parents:
        warnings.append("contains too many linked styles, some were ignored")
    text = "".join(line + "\n" for line in body.lines)
    if rules.has_uncertain:
        warnings.append("contains automatic numbers that may differ from Word")
    if rules.has_unknown:
        warnings.append(
            f"contains automatic numbers that are not known, marked with {UNREADABLE}"
        )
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


def load_parts(file) -> tuple[dict[str, list], dict]:
    """Return the content of the headers, footers, notes and list rules.

    The second value holds the addresses of the links in each part.
    """
    kinds = ("header", "footer", "footnotes", "endnotes", "numbering")
    parts = {kind: [] for kind in kinds}
    addresses = {file.element: load_addresses(file.part)}
    loaded = set()
    for relation in file.part.rels.values():
        kind = relation.reltype.rsplit("/", 1)[-1]
        if kind not in parts or relation.is_external:
            continue
        # A harmful file could list the same part thousands of times.
        part = relation.target_part
        if part.partname not in loaded:
            loaded.add(part.partname)
            root = parse_xml(part.blob)
            parts[kind].append(root)
            addresses[root] = load_addresses(part)
    return parts, addresses


def has_number_fields(root) -> bool:
    """Say if there are fields for which Word stores no number."""
    # Word can split the name of a field into several pieces.
    names = [piece.text or "" for piece in root.iter(qn("w:instrText"))]
    simple = [field.get(qn("w:instr"), "") for field in root.iter(qn("w:fldSimple"))]
    fields = "".join(names).upper() + " ".join(simple).upper()
    return "LISTNUM" in fields or "AUTONUM" in fields


class Styles:
    """The styles of a document. A style can be based on another one."""

    def __init__(self, styles: list):
        self.by_id = {style.styleId: style for style in styles}
        self.too_many_parents = False
        # Paragraphs without a style of their own have this one.
        self.default_id = next(
            (
                style.styleId
                for style in styles
                if style.get(qn("w:type")) == "paragraph"
                and style.get(qn("w:default")) in ("1", "true", "on")
            ),
            None,
        )
        self.parents = {}
        self.hidden = {}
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

    def is_hidden(self, style_id: str | None) -> bool:
        """Say if a style hides its paragraphs."""
        if style_id not in self.hidden:
            settings = (find_vanish(style) for style in self.with_parents(style_id))
            setting = next((found for found in settings if found is not None), None)
            self.hidden[style_id] = is_on(setting)
        return self.hidden[style_id]

    def find_fonts(self, own_style: str | None, style_id: str | None) -> tuple:
        """Return the fonts of a run's own style and its paragraph's style."""
        key = (own_style, style_id)
        if key not in self.fonts:
            styles = self.with_parents(own_style) + self.with_parents(style_id)
            self.fonts[key] = get_font(styles, "ascii"), get_font(styles, "hAnsi")
        return self.fonts[key]


@dataclass
class Shared:
    """What all parts of a document have in common."""

    styles: Styles
    notes: dict
    # The addresses of the links in each part, by the first element of the part.
    addresses: dict
    text_length: int = 0
    # How many fields have a command that is not complete.
    open_commands: int = 0

    def add_length(self, text: str) -> None:
        self.text_length += len(text)
        if self.text_length > MAX_TEXT_LENGTH:
            raise UnreadableFile("it contains too much text")


@dataclass
class Field:
    """A command of Word, such as a link. Its result follows as normal text."""

    # The paragraph where it starts, and its place in the pieces of this paragraph.
    paragraph: int
    start: int
    command: list[str] = field(default_factory=list)
    # If the command is not complete yet.
    is_command: bool = True


class TextCollector:
    """Collects the lines and headings of one part of a document."""

    def __init__(
        self,
        shared: Shared,
        counter: ListCounter,
        extras_counter: ListCounter | None = None,
    ):
        self.shared = shared
        self.styles = shared.styles
        self.notes = shared.notes
        self.counter = counter
        # Text boxes and notes must not change the numbers of the main text.
        self.extras_counter = extras_counter or ListCounter(counter.rules)
        # If true, the next paragraph belongs to the previous one.
        self.continues = False
        # The same, but the next paragraph is the first one of a table.
        self.continues_in_table = False
        self.is_cell = False
        self.is_merged_cell = False
        self.lines = []
        self.headings = []
        self.length = 0
        # The number and the text of the current paragraph so far.
        self.paragraph = 0
        self.pieces = []
        # The fields that are open, and those of them whose command is not complete.
        # A field can be inside the command of another one.
        self.fields = []
        self.commands = []
        # Where a link starts that continues in the next element.
        self.link_start = None
        # The addresses that were already read in the current drawing.
        self.drawing_addresses = set()

    def add_line(self, line: str) -> None:
        self.lines.append(line)
        self.length += len(line) + 1

    def read_blocks(self, element) -> None:
        """Read all paragraphs and tables inside this element."""
        for child in find_all(element, {PARAGRAPH, TABLE, SHAPE_PARAGRAPH}):
            if child.tag == PARAGRAPH:
                self.read_paragraph(child)
            elif child.tag == SHAPE_PARAGRAPH:
                self.read_shape_paragraph(child)
            else:
                self.read_table(child)

    def read_paragraph(self, paragraph) -> None:
        extras = []
        style_id = get_style(paragraph, "w:pPr", "w:pStyle")
        if style_id not in self.styles.by_id:
            style_id = self.styles.default_id
        self.paragraph += 1
        self.pieces = []
        for piece in self.read_text(paragraph, extras, style_id):
            self.pieces.append(piece)
        text = mark_unreadable("".join(self.pieces)).strip()
        label = self.read_label(paragraph, style_id, text)
        self.shared.add_length(label + text)
        if text:
            if label:
                text = f"{label} {text}"
            if self.is_heading(style_id):
                self.headings.append(Heading(" ".join(text.split()), self.length))
            self.add_line(text)
        elif label and label != "•" and self.is_cell:
            # Some tables have a column with only automatic numbers.
            self.add_line(label)
        # Text boxes and notes follow the paragraph that they belong to.
        main = self.counter, self.continues
        self.counter, self.continues = self.extras_counter, False
        for extra in extras:
            self.read_blocks(extra)
        self.counter, self.continues = main

    def read_shape_paragraph(self, paragraph) -> None:
        pieces = self.pieces = []
        start, address = 0, ""
        for piece in paragraph.iter(f"{DRAWING}t", f"{DRAWING}br"):
            is_break = piece.tag == f"{DRAWING}br"
            run = piece if is_break else piece.getparent()
            link = run.find(f"{DRAWING}rPr/{SHAPE_LINK}")
            next_address = "" if link is None else self.find_address(link)
            if is_break and run.find(f"{DRAWING}rPr") is None:
                next_address = address
            if next_address != address:
                # A link can be split into several pieces.
                pieces.append(self.show_link(address, start))
                start, address = len(pieces), next_address
            if is_break:
                pieces.append("\n")
                continue
            text = translate_symbols(piece.text or "", get_shape_font(piece, "latin"))
            symbol_font = get_shape_font(piece, "sym")
            pieces.append(
                LONE_SIGN.sub(
                    lambda sign, font=symbol_font: self.read_lone_sign(sign[0], font),
                    text,
                )
            )
        pieces.append(self.show_link(address, start))
        text = mark_unreadable("".join(pieces)).strip()
        self.shared.add_length(text)
        if text:
            self.add_line(text)

    def read_lone_sign(self, sign: str, font: str | None) -> str:
        """Read a sign of a pasted shape, which can be a letter or a symbol."""
        symbol = translate_symbols(sign, font)
        # A wrong symbol is worse than a mark, so "à" does not become "→".
        return UNREADABLE if sign.isalpha() and symbol != sign else symbol

    def read_label(self, paragraph, style_id: str | None, text: str) -> str:
        """Return the number or bullet that Word shows before a paragraph."""
        if self.is_part_of_another(paragraph, text):
            return ""
        continues, self.continues_in_table = self.continues_in_table, False
        if self.is_merged_cell or continues:
            # LibreOffice does not count these, but Word may.
            self.counter.warn_if_numbered(paragraph, style_id)
            return ""
        if self.is_hidden(paragraph, style_id):
            # LibreOffice counts these, but Word may not.
            self.counter.warn_if_numbered(paragraph, style_id)
        label = self.counter.next_label(paragraph, style_id)
        if label is None:
            return ""
        if label.text is None:
            # An empty paragraph outside a table adds no text, and so no mark.
            if text or self.is_cell:
                self.counter.rules.has_unknown = True
            return UNREADABLE
        return self.translate_label(label, paragraph, style_id)

    def is_hidden(self, paragraph, style_id: str | None) -> bool:
        settings = paragraph.find(qn("w:pPr"))
        setting = None if settings is None else find_vanish(settings)
        return self.styles.is_hidden(style_id) if setting is None else is_on(setting)

    def is_part_of_another(self, paragraph, text: str) -> bool:
        """Say if tracked changes delete this paragraph, or join it to the last."""
        end = f"{qn('w:pPr')}/{qn('w:rPr')}/"
        has_no_end = any(
            paragraph.find(end + qn(tag)) is not None for tag in ("w:del", "w:moveFrom")
        )
        if has_no_end and not text:
            return True
        # Without its end, a paragraph becomes one with the next paragraph.
        continues, self.continues = self.continues, has_no_end
        return continues

    def translate_label(self, label: Label, paragraph, style_id: str | None) -> str:
        settings = paragraph.find(qn("w:pPr"))
        places = [] if settings is None else [settings]
        fonts = self.styles.find_fonts(None, style_id)
        basic, other = (
            own or get_font(places, kind) or font
            for own, kind, font in zip(
                label.level.fonts, ("ascii", "hAnsi"), fonts, strict=True
            )
        )
        text = mark_unreadable(translate_text(label.text, basic, other)).strip()
        return "•" if label.level.kind == "bullet" and text in DECORATION else text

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
                if self.commands and not self.fields[-1].is_command:
                    # The result of a field inside the command of another one.
                    # It is also read as text, because a damaged field would
                    # otherwise hide all text after it.
                    self.commands[-1].command.append(child.text or "")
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
            elif child.tag == qn("w:hyperlink"):
                start = self.link_start
                start = len(self.pieces) if start is None else start
                self.link_start = None
                yield from self.read_text(child, extras, style_id, fonts)
                if self.continues_link(child):
                    self.link_start = start
                else:
                    address, place = self.find_target(child)
                    yield self.show_link(add_place(address, place), start)
            elif child.tag == qn("w:fldSimple"):
                start = len(self.pieces)
                yield from self.read_text(child, extras, style_id, fonts)
                yield self.show_link(read_command(child.get(qn("w:instr"), "")), start)
            elif child.tag == qn("w:instrText"):
                if self.commands:
                    self.commands[-1].command.append(child.text or "")
            elif child.tag == qn("w:fldChar"):
                yield from self.read_text(child, extras, style_id, fonts)
                yield self.read_field_mark(child.get(qn("w:fldCharType")))
            elif child.tag in (TEXT_BOX, SHAPE_TEXT):
                extras.append(child)
            elif child.tag in NOTE_KINDS:
                # Taking the note out means that it cannot be read twice.
                key = (NOTE_KINDS[child.tag], child.get(qn("w:id")))
                note = self.notes.pop(key, None)
                if note is not None:
                    extras.append(note)
            else:
                if child.tag in DRAWINGS:
                    self.drawing_addresses = set()
                if address := self.find_drawing_address(child):
                    yield self.show_link(address, len(self.pieces))
                yield from self.read_text(child, extras, style_id, fonts)

    def read_field_mark(self, kind: str | None) -> str:
        """Open or close a field. At its end, return the address of a link."""
        if kind == "begin":
            self.fields.append(Field(self.paragraph, len(self.pieces)))
            self.commands.append(self.fields[-1])
            self.shared.open_commands += 1
            return ""
        if kind not in ("separate", "end") or not self.fields:
            return ""
        field = self.fields[-1]
        if field.is_command:
            field.is_command = False
            self.commands.pop()
            self.shared.open_commands -= 1
        if kind == "separate":
            return ""
        self.fields.pop()
        if self.commands:
            # Word does not show what is inside the command of another field.
            return ""
        # Only the text of this paragraph can be compared with the address.
        start = field.start if field.paragraph == self.paragraph else 0
        return self.show_link(read_command("".join(field.command)), start)

    def find_target(self, link) -> tuple[str, str | None]:
        """Return the address of a link, and the place inside the page."""
        return self.find_address(link), link.get(qn("w:anchor"))

    def continues_link(self, link) -> bool:
        """Say if the next element is another part of the same link."""
        following = link.getnext()
        while following is not None and following.tag in INVISIBLE:
            following = following.getnext()
        return (
            following is not None
            and following.tag == link.tag
            and self.find_target(following) == self.find_target(link)
        )

    def find_address(self, link) -> str:
        """Return the address of a link that names an entry in the list."""
        root = link.getroottree().getroot()
        return self.shared.addresses.get(root, {}).get(link.get(LINK_ID), "")

    def find_drawing_address(self, element) -> str:
        """Return the address behind a picture or shape.

        Word often stores it for the whole drawing and again for the picture in it.
        """
        if not isinstance(element.tag, str):
            return ""
        if element.tag.startswith(OLD_SHAPE):
            return element.get("href", "")
        if element.tag != DRAWING_DETAILS and not element.tag.endswith(PART_DETAILS):
            return ""
        link = element.find(SHAPE_LINK)
        address = "" if link is None else self.find_address(link)
        if address in self.drawing_addresses:
            return ""
        self.drawing_addresses.add(address)
        return address

    def show_link(self, address: str, start: int) -> str:
        """Return an address to add, if the text since `start` does not show it."""
        if not address:
            return ""
        # A harmful file could make this compare the same long text again and again.
        start = max(start, len(self.pieces) - MAX_LINK_PIECES)
        pieces = [piece[-MAX_LINK_TEXT:] for piece in self.pieces[start:]]
        address = show_address(address, "".join(pieces)[-MAX_LINK_TEXT:])
        # A harmful file could use one long address for very many links.
        self.shared.add_length(address)
        return address

    def is_heading(self, style_id: str | None) -> bool:
        styles = self.styles.with_parents(style_id)
        name = styles[0].name_val or "" if styles else ""
        return name.lower().startswith(("heading", "title"))

    def find_fonts(self, run, style_id: str | None) -> tuple:
        """Return the fonts of a run, from itself or from its styles."""
        own_style = get_style(run, "w:rPr", "w:rStyle")
        basic, other = self.styles.find_fonts(own_style, style_id)
        return get_font([run], "ascii") or basic, get_font([run], "hAnsi") or other

    def read_table(self, table) -> None:
        rows = []
        for row in find_all(table, {ROW}):
            if is_skipped(row):
                continue
            cells = [cell for cell in find_all(row, {CELL}) if not is_skipped(cell)]
            if cells:
                rows.append(cells)
        if not rows:
            # A completely deleted table no longer separates two paragraphs.
            return
        self.continues_in_table |= self.continues
        self.continues = False
        for name in ("w:tblCaption", "w:tblDescription"):
            setting = table.find(f"{qn('w:tblPr')}/{qn(name)}")
            text = "" if setting is None else setting.get(qn("w:val"), "")
            text = mark_unreadable(" ".join(text.split()))
            if text:
                self.shared.add_length(text)
                self.add_line(text)
        for cells in rows:
            if len(cells) == 1:
                # Such tables are often only a frame around normal text.
                outside = self.is_cell, self.is_merged_cell
                self.is_cell = True
                self.is_merged_cell |= is_merged(cells[0])
                self.read_blocks(cells[0])
                self.is_cell, self.is_merged_cell = outside
                self.continues = False
                continue
            texts = [self.read_cell(cell) for cell in cells]
            if any(texts):
                self.add_line(" | ".join(texts))
        self.continues_in_table = False

    def read_cell(self, cell) -> str:
        collector = TextCollector(self.shared, self.counter, self.extras_counter)
        collector.is_cell = True
        collector.continues_in_table = self.continues_in_table
        self.continues_in_table = False
        collector.is_merged_cell = self.is_merged_cell or is_merged(cell)
        collector.read_blocks(cell)
        return " ".join(" ".join(collector.lines).split())


def is_skipped(element) -> bool:
    """Say if this element is not part of the text, also a deleted row or cell."""
    if element.tag == ROW:
        return element.find(f"{qn('w:trPr')}/{qn('w:del')}") is not None
    if element.tag == CELL:
        return element.find(f"{qn('w:tcPr')}/{qn('w:cellDel')}") is not None
    return element.tag in SKIPPED


def find_vanish(element):
    """Return the setting that hides text, of a style or the end of a paragraph."""
    return element.find(f"{qn('w:rPr')}/{qn('w:vanish')}")


def is_merged(cell) -> bool:
    """Say if a cell is hidden, because the cell above covers it."""
    merge = cell.find(f"{qn('w:tcPr')}/{qn('w:vMerge')}")
    return merge is not None and merge.get(qn("w:val")) != "restart"


def get_style(element, settings: str, name: str) -> str | None:
    """Return the identifier of the style of a paragraph or run."""
    style = element.find(f"{qn(settings)}/{qn(name)}")
    return None if style is None else style.get(qn("w:val"))


def get_shape_font(piece, kind: str) -> str | None:
    """Return the normal or the symbol font of text in a pasted shape."""
    font = piece.getparent().find(f"{DRAWING}rPr/{DRAWING}{kind}")
    return None if font is None else font.get("typeface")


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
