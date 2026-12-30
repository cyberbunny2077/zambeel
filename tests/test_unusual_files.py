"""Tests for reading unusual, damaged and harmful files."""

import struct
import subprocess
import sys
import tracemalloc
import zipfile
import zlib

import docx
import docx.enum.style
import pytest
from docx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from pypdfium2.raw import FPDF_SYSFONTINFO, FPDF_SetSystemFontInfo

from zambeel import docx_reader, readers
from zambeel.documents import UNREADABLE
from zambeel.readers import read_document
from zambeel.symbols import translate_pdf_symbol

TRACKED = "contains tracked changes, read as if all were accepted"


def xml(content):
    """Turn "<w:p>...</w:p>" into an element, adding the namespace."""
    end = min(content.index(mark) for mark in (" ", ">", "/") if mark in content[1:])
    return parse_xml(f"{content[:end]} {nsdecls('w')}{content[end:]}")


def paragraph(text):
    return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"


@pytest.fixture(scope="module", autouse=True)
def hide_installed_fonts():
    """Let PDFium find no fonts on the computer.

    Windows has the font Wingdings and Linux does not, so without this the same
    PDF gives different results. PDFium keeps this setting until Python ends,
    so it also affects the test files that run after this one.
    """
    fonts = FPDF_SYSFONTINFO(version=1)
    kinds = dict(FPDF_SYSFONTINFO._fields_)
    fonts.MapFont = kinds["MapFont"](lambda *details: None)
    fonts.GetFont = kinds["GetFont"](lambda *details: None)
    FPDF_SetSystemFontInfo(fonts)
    # PDFium uses this object later, so Python must not delete it.
    hide_installed_fonts.fonts = fonts


@pytest.fixture
def word():
    return docx.Document()


@pytest.fixture
def read(tmp_path):
    """Save a Word document, and read it with Zambeel."""

    def save_and_read(word):
        path = tmp_path / "test.docx"
        word.save(path)
        return read_document(path)

    return save_and_read


def add_to_body(word, content):
    word.element.body.insert(len(word.element.body) - 1, xml(content))


def make_pdf(pages, characters="", trailer="", catalog="", font="", page=""):
    """Build a small PDF. Each page is a list of (font size, text) lines."""
    objects = [
        f"<</Type/Catalog/Pages 2 0 R{catalog}>>",
        f"<</Type/Pages/Count {len(pages)}/Kids["
        + " ".join(f"{5 + 2 * i} 0 R" for i in range(len(pages)))
        + "]>>",
        "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/ToUnicode 4 0 R"
        f"{font}>>",
        f"<</Length {len(characters)}>>stream\n{characters}\nendstream",
    ]
    for i, lines in enumerate(pages):
        content = "\n".join(
            f"BT /F {size} Tf 50 {700 - 30 * row} Td ({text}) Tj ET"
            for row, (size, text) in enumerate(lines)
        )
        objects += [
            "<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]"
            f"/Resources<</Font<</F 3 0 R>>>>/Contents {6 + 2 * i} 0 R{page}>>",
            f"<</Length {len(content)}>>stream\n{content}\nendstream",
        ]
    data = "%PDF-1.7\n"
    table = f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for number, content in enumerate(objects, start=1):
        table += f"{len(data):010} 00000 n \n"
        data += f"{number} 0 obj\n{content}\nendobj\n"
    trailer = f"trailer<</Size {len(objects) + 1}/Root 1 0 R{trailer}>>"
    return (f"{data}{table}{trailer}\nstartxref\n{len(data)}\n%%EOF").encode()


def show_tilde_as(code):
    """Tell a PDF that "~" stands for another character."""
    return (
        "/CIDInit /ProcSet findresource begin 12 dict begin begincmap "
        "/CMapName /X def /CMapType 2 def "
        "1 begincodespacerange <00> <FF> endcodespacerange "
        f"1 beginbfchar <7E> <{code}> endbfchar endcmap end end"
    )


def test_tracked_changes_are_read_as_accepted(word, read):
    add_to_body(
        word,
        "<w:p><w:r><w:t>The rent is </w:t></w:r>"
        "<w:del><w:r><w:delText>900</w:delText></w:r></w:del>"
        "<w:ins><w:r><w:t>1000</w:t></w:r></w:ins>"
        "<w:r><w:t> euros.</w:t></w:r></w:p>",
    )
    table = word.add_table(2, 2)
    table.cell(0, 0).text = "old row"
    table.rows[0]._tr.get_or_add_trPr().append(xml("<w:del/>"))
    table.cell(1, 0).text = "new row"

    document = read(word)
    assert document.text == "The rent is 1000 euros.\nnew row | \n"
    assert document.warnings == (TRACKED,)


def test_moved_text_is_read_only_at_its_new_place(word, read):
    moved = "<w:r><w:t>Moved.</w:t></w:r>"
    add_to_body(word, f"<w:p><w:moveFrom>{moved}</w:moveFrom></w:p>")
    add_to_body(word, paragraph("Middle."))
    add_to_body(word, f"<w:p><w:moveTo>{moved}</w:moveTo></w:p>")

    document = read(word)
    assert document.text == "Middle.\nMoved.\n"
    assert document.warnings == (TRACKED,)


def test_form_fields_are_read(word, read):
    add_to_body(
        word, f"<w:sdt><w:sdtContent>{paragraph('Name: Ada')}</w:sdtContent></w:sdt>"
    )
    add_to_body(
        word,
        "<w:p><w:r><w:t>Date: </w:t></w:r><w:sdt><w:sdtContent>"
        "<w:r><w:t>1 May</w:t></w:r></w:sdtContent></w:sdt></w:p>",
    )
    assert read(word).text == "Name: Ada\nDate: 1 May\n"


def test_table_inside_a_table_is_read(word, read):
    outer = word.add_table(1, 2)
    outer.cell(0, 0).text = "Fees"
    inner = outer.cell(0, 1).add_table(1, 2)
    inner.cell(0, 0).text = "Setup"
    inner.cell(0, 1).text = "20 euros"
    assert read(word).text == "Fees | Setup | 20 euros\n"


def test_heading_in_a_frame_table_is_found(word, read):
    cell = word.add_table(1, 1).cell(0, 0)
    cell.paragraphs[0].text = "Pets"
    cell.paragraphs[0].style = "Heading 1"
    cell.add_paragraph("Pets need consent.")

    document = read(word)
    assert document.text == "Pets\nPets need consent.\n"
    assert document.heading_at(document.text.index("need")) == "Pets"


def test_merged_cells_are_read_once(word, read):
    table = word.add_table(2, 3)
    table.cell(0, 0).merge(table.cell(0, 1)).text = "Total"
    table.cell(0, 2).text = "50"
    table.cell(1, 0).text = "Tax"
    assert read(word).text == "Total | 50\nTax |  | \n"


def test_very_long_and_wide_merges_are_read(word, read):
    rows = "".join(
        f'<w:tr><w:tc><w:tcPr><w:gridSpan w:val="1000000000"/><w:vMerge{start}/>'
        f"</w:tcPr>{paragraph(text)}</w:tc><w:tc>{paragraph(text)}</w:tc></w:tr>"
        for start, text in [(' w:val="restart"', "first")] + [("", "next")] * 1500
    )
    add_to_body(word, f"<w:tbl>{rows}</w:tbl>")
    assert len(read(word).text.splitlines()) == 1501


@pytest.mark.parametrize("kind", ["footnote", "endnote"])
def test_notes_follow_their_paragraph(word, read, kind):
    # The note refers to itself, which must not cause an endless loop.
    reference = f'<w:r><w:{kind}Reference w:id="2"/></w:r>'
    note = (
        f"<w:{kind}s {nsdecls('w')}><w:{kind} w:id=\"2\"><w:p><w:r>"
        f"<w:t>Except in May.</w:t></w:r>{reference}</w:p></w:{kind}></w:{kind}s>"
    )
    part = Part(
        PackURI(f"/word/{kind}s.xml"),
        getattr(CONTENT_TYPE, f"WML_{kind.upper()}S"),
        note.encode(),
        word.part.package,
    )
    word.part.relate_to(part, getattr(RELATIONSHIP_TYPE, f"{kind.upper()}S"))
    add_to_body(word, f"<w:p><w:r><w:t>Pay monthly.</w:t></w:r>{reference}</w:p>")
    add_to_body(word, paragraph("Next."))
    assert read(word).text == "Pay monthly.\nExcept in May.\nNext.\n"


def test_text_box_is_read_once(word, read):
    # Word saves a second copy of each text box for old programs.
    compatibility = "http://schemas.openxmlformats.org/markup-compatibility/2006"
    box = f"<w:txbxContent>{paragraph('In the box')}</w:txbxContent>"
    add_to_body(
        word,
        f'<w:p xmlns:mc="{compatibility}"><w:r><w:t>Before</w:t></w:r>'
        f"<w:r><mc:AlternateContent><mc:Choice>{box}</mc:Choice>"
        f"<mc:Fallback>{box}</mc:Fallback></mc:AlternateContent></w:r></w:p>",
    )
    assert read(word).text == "Before\nIn the box\n"


def test_text_in_a_pasted_shape_is_read(word, read):
    main = "http://schemas.openxmlformats.org/drawingml/2006/main"
    canvas = "http://schemas.openxmlformats.org/drawingml/2006/lockedCanvas"
    box = '<a:rPr><a:latin typeface="Wingdings"/></a:rPr>'
    add_to_body(
        word,
        "<w:p><w:r><w:t>Before</w:t></w:r><w:r><w:drawing>"
        f'<lc:lockedCanvas xmlns:lc="{canvas}" xmlns:a="{main}"><a:sp><a:txSp>'
        "<a:txBody><a:p><a:r><a:t>Notice period:</a:t></a:r><a:br/>"
        "<a:r><a:t>3 months</a:t></a:r></a:p>"
        f"<a:p><a:r>{box}<a:t>þ</a:t></a:r><a:r><a:t> Pets allowed</a:t></a:r></a:p>"
        "</a:txBody></a:txSp></a:sp></lc:lockedCanvas></w:drawing></w:r>"
        "<w:r><w:t> and after</w:t></w:r></w:p>",
    )
    document = read(word)
    assert document.text == (
        "Before and after\nNotice period:\n3 months\n☑ Pets allowed\n"
    )
    assert document.warnings == ()


@pytest.mark.parametrize(
    "text, expected",
    [
        # A single letter can be a word, such as "à" in French.
        ("à la carte", f"{UNREADABLE} la carte"),
        ("þ Pets", f"{UNREADABLE} Pets"),
        ("¨ Pets", "☐ Pets"),
        ("\uf0fePets", "☑Pets"),
        ("Kündigung à Miete", f"Kündigung {UNREADABLE} Miete"),
        ("Übergabe, § 8, 3 × 4, 20 °C", "Übergabe, § 8, 3 × 4, 20 °C"),
        ("é Pets", f"{UNREADABLE} Pets"),
    ],
)
def test_symbol_font_of_a_pasted_shape(word, read, text, expected):
    main = "http://schemas.openxmlformats.org/drawingml/2006/main"
    font = '<a:rPr><a:sym typeface="Wingdings"/></a:rPr>'
    add_to_body(
        word,
        f'<w:p xmlns:a="{main}"><w:r><w:drawing><a:txBody><a:p><a:r>{font}'
        f"<a:t>{text}</a:t></a:r></a:p></a:txBody></w:drawing></w:r></w:p>",
    )
    assert read(word).text == f"{expected}\n"


def test_headers_and_footers_are_read_once_and_have_no_heading(word, read):
    word.add_heading("Rent")
    second = word.add_section()
    second.header.is_linked_to_previous = False
    for section in word.sections:
        section.header.paragraphs[0].text = "Contract 42"
    word.sections[0].footer.paragraphs[0].text = "Example Ltd"

    document = read(word)
    assert document.text == "Contract 42\nExample Ltd\nRent\n"
    assert document.heading_at(0) is None


def test_different_headers_are_read_completely(word, read):
    word.add_section().header.is_linked_to_previous = False
    for section, role in zip(word.sections, ["Tenant", "Landlord"], strict=True):
        section.header.paragraphs[0].text = role
        section.header.add_paragraph("Ada")
    text = read(word).text
    assert "Tenant\nAda\n" in text
    assert "Landlord\nAda\n" in text


def test_part_listed_many_times_is_loaded_once(word, read, monkeypatch):
    word.sections[0].header.paragraphs[0].text = "Contract 42"
    header = word.sections[0].header.part
    for number in range(50):
        word.part.rels.add_relationship(
            RELATIONSHIP_TYPE.HEADER, header, f"extra{number}"
        )
    loaded = []
    monkeypatch.setattr(
        docx_reader, "parse_xml", lambda blob: loaded.append(1) or parse_xml(blob)
    )
    assert read(word).text == "Contract 42\n"
    # The header, and the rules for lists.
    assert len(loaded) == 2


def test_deleted_cell_is_left_out(word, read):
    table = word.add_table(1, 3)
    for cell, text in zip(table.rows[0].cells, ["Rent", "900", "1000"], strict=True):
        cell.text = text
    table.cell(0, 1)._tc.get_or_add_tcPr().append(xml("<w:cellDel/>"))

    document = read(word)
    assert document.text == "Rent | 1000\n"
    assert document.warnings == (TRACKED,)


@pytest.mark.parametrize(
    "content, message",
    [
        ('<w:p><w:r><w:commentReference w:id="1"/></w:r></w:p>', "comments"),
        ('<w:p><w:r><w:sym w:char="F099"/></w:r></w:p>', "unreadable"),
        ("<w:p><w:r><w:fldChar><w:ddList/></w:fldChar></w:r></w:p>", "selection"),
        ("<w:altChunk/>", "embedded document"),
    ],
    ids=["comment", "symbol", "old list", "embedded"],
)
def test_content_that_is_not_read_causes_a_warning(word, read, content, message):
    add_to_body(word, paragraph("Text"))
    assert read(word).warnings == ()
    add_to_body(word, content)
    (warning,) = read(word).warnings
    assert message in warning


@pytest.mark.parametrize(
    "content, expected",
    [
        ('<w:sym w:font="Wingdings" w:char="F0FE"/>', "☑"),
        ('<w:sym w:font="Wingdings" w:char="F0A8"/>', "☐"),
        ('<w:sym w:font="Unknown" w:char="F0FE"/>', UNREADABLE),
        ('<w:sym w:font="Wingdings" w:char="wrong"/>', UNREADABLE),
        ('<w:sym w:font="Wingdings" w:char="D83D"/>', UNREADABLE),
        ('<w:sym w:font="Arial" w:char="20AC"/>', "€"),
        ("<w:t>\uf0fe</w:t>", UNREADABLE),
        ("<w:fldChar><w:checkBox><w:checked/></w:checkBox></w:fldChar>", "☒"),
        (
            '<w:fldChar><w:checkBox><w:default w:val="1"/><w:checked w:val="0"/>'
            "</w:checkBox></w:fldChar>",
            "☐",
        ),
        ("<w:fldChar><w:checkBox><w:default/></w:checkBox></w:fldChar>", "☒"),
        (
            '<w:fldChar><w:checkBox><w:checked w:val="off"/></w:checkBox></w:fldChar>',
            "☐",
        ),
    ],
)
def test_symbols_and_checkboxes_keep_their_meaning(word, read, content, expected):
    add_to_body(word, f"<w:p><w:r>{content}<w:t> Pets allowed</w:t></w:r></w:p>")
    document = read(word)
    assert document.text == f"{expected} Pets allowed\n"
    assert ("unreadable" in str(document.warnings)) == (expected == UNREADABLE)


@pytest.mark.parametrize(
    "font, letters, expected",
    [
        ("Wingdings", "þ", "☑"),
        ("wingdings", "\uf0a8 o", "☐ ☐"),
        ("Wingdings 2", "R", "☑"),
        ("Symbol", "\xa0 45,00", "€ 45,00"),
        ("Symbol", "abg £", "αβγ ≤"),
        ("Wingdings", "A", UNREADABLE),
        ("Webdings", "a", UNREADABLE),
        ("Wingdings", "☒", "☒"),
        ("Arial", "þ A", "þ A"),
    ],
)
@pytest.mark.parametrize("place", ["text", "text style", "paragraph style", "parent"])
def test_symbol_fonts_keep_their_meaning(word, read, font, letters, expected, place):
    fonts = xml(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>')
    kinds = docx.enum.style.WD_STYLE_TYPE
    paragraph = word.add_paragraph()
    run = paragraph.add_run(letters)
    if place == "text":
        run._r.get_or_add_rPr().append(fonts)
    elif place == "text style":
        run.style = word.styles.add_style("Box", kinds.CHARACTER)
        run.style.element.get_or_add_rPr().append(fonts)
    else:
        parent = paragraph.style = word.styles.add_style("Box", kinds.PARAGRAPH)
        parent.element.get_or_add_rPr().append(fonts)
        if place == "parent":
            paragraph.style = word.styles.add_style("Child", kinds.PARAGRAPH)
            paragraph.style.base_style = parent
    paragraph.add_run(" end").font.name = "Arial"

    document = read(word)
    assert document.text == f"{expected} end\n"
    assert ("unreadable" in str(document.warnings)) == (UNREADABLE in expected)


def test_basic_letters_can_have_another_font(word, read):
    fonts = '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Wingdings"/></w:rPr>'
    add_to_body(word, f"<w:p><w:r>{fonts}<w:t>o þ</w:t></w:r></w:p>")
    assert read(word).text == "o ☑\n"


def test_styles_based_on_each_other_are_not_a_problem(word, read):
    kind = docx.enum.style.WD_STYLE_TYPE.PARAGRAPH
    first = word.styles.add_style("First", kind)
    second = word.styles.add_style("Second", kind)
    first.base_style, second.base_style = second, first
    word.add_paragraph("Text", style=first)
    assert read(word).text == "Text\n"


def test_too_many_linked_styles_cause_a_warning(word, read):
    kind = docx.enum.style.WD_STYLE_TYPE.PARAGRAPH
    style = None
    for number in range(docx_reader.MAX_LINKED_STYLES + 1):
        parent, style = style, word.styles.add_style(f"Style {number}", kind)
        style.base_style = parent
    word.add_paragraph("Text", style=style)
    document = read(word)
    assert document.text == "Text\n"
    assert "too many linked styles" in document.warnings[0]


def test_inherited_numbers_in_a_table_are_read(word, read):
    style = word.styles.add_style("Clause", docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = word.styles["List Number"]
    table = word.add_table(1, 2)
    table.cell(0, 0).text = "Fee"
    table.cell(0, 0).paragraphs[0].style = style
    document = read(word)
    assert document.text == "1. Fee | \n"
    assert document.warnings == ()


def test_heading_has_the_same_mark_as_the_text(word, read):
    word.add_heading("Rent \uf0fe")
    document = read(word)
    assert document.headings[0].text == document.text.strip() == f"Rent {UNREADABLE}"


def test_warnings_explain_why_no_text_was_found(word, read):
    add_to_body(word, "<w:altChunk/>")
    with pytest.raises(ValueError, match="no text found: .*embedded document"):
        read(word)


def test_style_without_a_type_is_not_a_problem(word, read):
    word.add_heading("Rent")
    for style in word.styles.element.style_lst:
        style.attrib.pop(qn("w:type"), None)
    assert read(word).headings[0].text == "Rent"


def test_missing_style_is_not_a_problem(word, read):
    word.add_paragraph("Text")
    for style in list(word.styles.element.style_lst):
        word.styles.element.remove(style)
    assert read(word).text == "Text\n"


def test_pages_without_text_cause_a_warning(tmp_path):
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "one")], [], [(10, "three")], []]))
    document = read_document(path)

    assert document.page_at(document.text.index("three")) == 3
    assert document.warnings[0].endswith("maybe scans: 2, 4")


@pytest.mark.parametrize("code", ["D83DDE00", "0002"], ids=["emoji", "invisible"])
def test_heading_is_found_after_special_characters(tmp_path, code):
    lines = [
        (10, "~~~~~~ normal text before the heading"),
        (20, "Heading"),
        (10, "x"),
        (10, "normal text after the heading"),
    ]
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([lines], show_tilde_as(code)))
    assert [h.text for h in read_document(path).headings] == ["Heading"]


@pytest.mark.parametrize("code", ["0000", "0002", "001F", "FFFE", "F0FE", "D83D"])
def test_unreadable_characters_are_marked(tmp_path, code):
    second = [(10, "~" * 1500 + " start"), (10, "Rent: ~~~ euros"), (10, "~")]
    pages = [[(10, "fine")], second]
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf(pages, show_tilde_as(code)))

    document = read_document(path)
    mark = UNREADABLE
    assert document.text == f"fine\n{mark} start\nRent: {mark} euros\n{mark}\n"
    assert document.warnings == (
        f"unreadable characters, marked with {mark}, on pages: 2",
    )


def test_character_missing_in_the_font_is_not_read_as_a_letter(tmp_path):
    # The PDF says that code 65, usually an "A", is something without a name.
    path = tmp_path / "test.pdf"
    font = "/Encoding<</Differences[65/g123]>>"
    path.write_bytes(make_pdf([[(10, "Rent: 9A0 euros")]], font=font))
    assert read_document(path).text == f"Rent: 9{UNREADABLE}0 euros\n"


@pytest.mark.parametrize(
    "font, kind, text, expected",
    [
        ("Wingdings", "Type1", "o", "☐"),
        ("Wingdings", "Type1", r"o \376", "☐ ☑"),
        ("ABCDEF+Wingdings-Regular", "TrueType", r"\376", "☑"),
        ("Wingdings2", "TrueType", "R", "☑"),
        ("Wingdings", "TrueType", "A", UNREADABLE),
        ("Webdings", "TrueType", "a", UNREADABLE),
        # PDFium takes this symbol for a dash.
        ("Wingdings", "Type1", r"\261", UNREADABLE),
        # PDFium takes these symbols for "€", "•" and "¨".
        ("Wingdings", "TrueType", r"\200", UNREADABLE),
        ("Wingdings", "Type1", r"\267", UNREADABLE),
        ("Wingdings", "Type1", r"\310", UNREADABLE),
        ("Symbol", "Type1", r"a \240 \264 \261 1", "α € × ± 1"),
        ("SymbolMT", "TrueType", r"a \264 \261 1", "α × ± 1"),
        ("ZapfDingbats", "Type1", "o", "❏"),
        ("Helvetica", "Type1", "o A", "o A"),
    ],
)
def test_symbol_fonts_in_a_pdf(tmp_path, font, kind, text, expected):
    settings = f"/Subtype/{kind}/BaseFont/{font}"
    if kind == "TrueType":
        settings += (
            "/FirstChar 32/LastChar 32/Widths[500]/FontDescriptor"
            f"<</Type/FontDescriptor/FontName/{font}/Flags 4>>"
        )
    pdf = make_pdf([[(10, text)]]).replace(
        b"/Subtype/Type1/BaseFont/Helvetica/ToUnicode 4 0 R", settings.encode()
    )
    path = tmp_path / "test.pdf"
    path.write_bytes(pdf)
    if expected == UNREADABLE:
        with pytest.raises(ValueError, match="unreadable characters"):
            read_document(path)
    else:
        assert read_document(path).text == f"{expected}\n"


def make_pdf_with_symbols(items, group="", characters=""):
    """Build a PDF from (font, x, y, text) items. Font S is not included."""
    content = " ".join(
        f"BT /{font} 10 Tf {x} {y} Td ({text}) Tj ET" for font, x, y, text in items
    )
    fonts = (
        "/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica"
        "/ToUnicode 6 0 R>>/S<</Type/Font/Subtype/Type1/BaseFont/Wingdings>>>>"
    )
    # If there is a group, it holds the items, and is moved to another place.
    page = group or content
    objects = [
        "<</Type/Catalog/Pages 2 0 R>>",
        "<</Type/Pages/Count 1/Kids[3 0 R]>>",
        f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]{fonts}"
        "/XObject<</G 5 0 R>>>>/Contents 4 0 R>>",
        f"<</Length {len(page)}>>stream\n{page}\nendstream",
        f"<</Type/XObject/Subtype/Form/BBox[0 0 600 800]{fonts}>>"
        f"/Length {len(content)}>>stream\n{content}\nendstream",
        f"<</Length {len(characters)}>>stream\n{characters}\nendstream",
    ]
    data = "%PDF-1.7\n"
    table = f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for number, item in enumerate(objects, start=1):
        table += f"{len(data):010} 00000 n \n"
        data += f"{number} 0 obj\n{item}\nendobj\n"
    trailer = f"trailer<</Size {len(objects) + 1}/Root 1 0 R>>"
    return f"{data}{table}{trailer}\nstartxref\n{len(data)}\n%%EOF".encode()


BOX = r"\376"


@pytest.mark.parametrize(
    "items, expected",
    [
        ([("S", 50, 700, BOX), ("F", 70, 700, "Pets")], "� Pets"),
        ([("F", 70, 700, "Pets"), ("S", 150, 700, BOX)], "Pets �"),
        (
            [("F", 50, 700, "Dogs"), ("S", 100, 700, BOX), ("F", 120, 700, "Cats")],
            "Dogs � Cats",
        ),
        (
            [
                ("F", 70, 700, "Dogs"),
                ("S", 50, 680, BOX),
                ("F", 70, 680, "Cats"),
                ("F", 70, 660, "Birds"),
            ],
            "Dogs\n� Cats\nBirds",
        ),
        (
            [("F", 50, 700, "Top"), ("S", 50, 650, BOX), ("F", 50, 600, "End")],
            "Top\n�\nEnd",
        ),
        (
            [("S", 50, 700, BOX), ("F", 70, 700, "Dogs"), ("S", 50, 680, BOX)]
            + [("F", 70, 680, "Cats")],
            "� Dogs\n� Cats",
        ),
    ],
    ids=["before", "after", "between", "second line", "own line", "two"],
)
@pytest.mark.parametrize("group", ["", "q 1 0 0 1 20 -30 cm /G Do Q"])
def test_dropped_symbol_is_marked_in_its_place(tmp_path, items, expected, group):
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf_with_symbols(items, group))
    document = read_document(path)
    # PDFium may add a space of its own, next to the one of the mark.
    assert document.text.replace("  ", " ") == f"{expected}\n"
    assert document.warnings == (
        f"unreadable characters, marked with {UNREADABLE}, on pages: 1",
    )


def test_space_in_a_symbol_font_of_a_word_file_is_kept(word, read):
    run = word.add_paragraph("Pets ").add_run("\uf06f\uf020\uf0fe")
    run.font.name = "Wingdings"
    document = read(word)
    assert document.text == "Pets ☐ ☑\n"
    assert document.warnings == ()
    # In a PDF, the meaning is not certain, so the space is marked.
    assert translate_pdf_symbol("\uf020", "Wingdings", is_number=False) == UNREADABLE


@pytest.mark.skipif(sys.platform != "win32", reason="needs the font Wingdings")
def test_installed_symbol_font_is_read(tmp_path):
    path = tmp_path / "test.pdf"
    items = [("S", 50, 700, BOX), ("F", 70, 700, "Pets")]
    path.write_bytes(make_pdf_with_symbols(items))
    # The fonts are hidden in this Python, so a new one reads the file.
    code = (
        "import sys, pathlib; from zambeel.readers import read_document; "
        "document = read_document(pathlib.Path(sys.argv[1])); "
        "print(ascii((document.text, document.warnings)))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code, path], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == ascii(("☑ Pets\n", ()))


@pytest.mark.parametrize(
    "character, expected", [("\xfe", "☑"), ("A", UNREADABLE), (" ", UNREADABLE)]
)
def test_symbol_with_only_a_number(character, expected):
    # Number 32 is usually a space, but a PDF can use it for another symbol.
    assert translate_pdf_symbol(character, "Wingdings", is_number=True) == expected


@pytest.mark.parametrize(
    "font, code, expected",
    [("Wingdings", "2611", "☑"), ("Wingdings", "F0A8", "☐"), ("Symbol", "2022", "•")],
)
def test_symbol_with_a_known_meaning_is_kept(tmp_path, font, code, expected):
    pdf = make_pdf([[(10, "~")]], show_tilde_as(code))
    path = tmp_path / "test.pdf"
    path.write_bytes(pdf.replace(b"Helvetica", font.encode()))
    assert read_document(path).text == f"{expected}\n"


@pytest.mark.parametrize("kind, warns", [("FreeText", True), ("Link", False)])
def test_notes_on_a_pdf_page_cause_a_warning(tmp_path, kind, warns):
    note = f"/Annots[<</Type/Annot/Subtype/{kind}/Rect[9 9 99 99]/Contents(Hi)>>]"
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "text")]], page=note))
    expected = ("notes or drawings that were not read, on pages: 1",)
    assert read_document(path).warnings == (expected if warns else ())


def test_unknown_symbol_of_an_included_font_is_marked(tmp_path, monkeypatch):
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf_with_symbols([("S", 50, 700, r"o \376")]))
    assert read_document(path).text == "☐ ☑\n"
    # Building a font file is not worth it, so only the answer is changed.
    monkeypatch.setattr(readers, "FPDFFont_GetIsEmbedded", lambda font: 1)
    assert read_document(path).text == f"☐ {UNREADABLE}\n"


def test_mark_is_next_to_the_closest_text(tmp_path):
    path = tmp_path / "test.pdf"
    left = [("F", 50, 700, "Pets allowed"), ("S", 115, 700, BOX)]
    left += [("F", 50, 680, "Dogs allowed")]
    right = [("F", 350, 700, "Rent is due"), ("S", 335, 680, BOX)]
    right += [("F", 350, 680, "Fees are due")]
    path.write_bytes(make_pdf_with_symbols(left + right))
    text = read_document(path).text
    assert "Pets allowed �" in text
    assert "� Rent" not in text
    assert "� Fees are due" in text


@pytest.mark.parametrize(
    "code, character", [("D83DDE00", "😀"), ("00660069", "fi")], ids=["emoji", "fi"]
)
def test_mark_does_not_split_a_character(tmp_path, code, character):
    box = [("S", 90, 700, BOX)]
    path = tmp_path / "test.pdf"
    items = [("F", 50, 700, "Pets ~")] + box
    path.write_bytes(make_pdf_with_symbols(items, characters=show_tilde_as(code)))
    text = read_document(path).text
    assert text.replace("  ", " ") == f"Pets {character} {UNREADABLE}\n"


def test_mark_on_its_own_line_is_not_a_heading(tmp_path):
    path = tmp_path / "test.pdf"
    path.write_bytes(
        make_pdf(
            [[(20, "~"), (20, "Heading"), (10, "normal text that is longer")]],
            show_tilde_as("0000"),
        )
    )
    document = read_document(path)
    assert document.text.startswith(UNREADABLE)
    assert [h.text for h in document.headings] == ["Heading"]


def test_very_many_dropped_symbols_get_one_mark(tmp_path, monkeypatch):
    monkeypatch.setattr(readers, "MAX_DROPPED_SYMBOLS", 2)
    path = tmp_path / "test.pdf"
    boxes = [("S", 50, 700 - 20 * row, BOX) for row in range(3)]
    path.write_bytes(make_pdf_with_symbols([("F", 70, 700, "Pets")] + boxes))
    document = read_document(path)
    assert document.text == f"Pets\n{UNREADABLE}\n"
    assert "on pages: 1" in document.warnings[0]


def test_file_with_only_unreadable_characters_is_refused(tmp_path):
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "~~~")]], show_tilde_as("0002")))
    with pytest.raises(ValueError, match="no text found: unreadable characters"):
        read_document(path)


def test_pdf_form_causes_a_warning(tmp_path):
    path = tmp_path / "test.pdf"
    form = "/AcroForm<</Fields[5 0 R]>>"
    pdf = make_pdf([[(10, "text")]], catalog=form)
    path.write_bytes(pdf)
    assert read_document(path).warnings == (
        "contains a form, whose fields were not read",
    )


def test_word_split_at_the_end_of_a_line_is_kept(tmp_path):
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "The agree-"), (10, "ment ends.")]]))
    assert read_document(path).text == "The agree-\nment ends.\n"


@pytest.mark.parametrize("name", ["test.pdf", "test.docx"])
@pytest.mark.parametrize(
    "content, message",
    [
        (b"", "may be damaged"),
        (b"not a document", "may be damaged"),
        (b"\xd0\xcf\x11\xe0 old", "protected by a password, or an old Word file"),
    ],
    ids=["empty", "damaged", "old or protected"],
)
def test_unreadable_file_is_reported(tmp_path, name, content, message):
    path = tmp_path / name
    path.write_bytes(content)
    with pytest.raises(ValueError, match=f"{name}: .*{message}"):
        read_document(path)


def test_protected_pdf_is_reported(tmp_path):
    keys = f"/O<{'11' * 32}>/U<{'22' * 32}>"
    locked = f"/ID[<00><00>]/Encrypt<</Filter/Standard/V 1/R 2/P -4{keys}>>"
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "secret")]], trailer=locked))
    with pytest.raises(ValueError, match="protected by a password"):
        read_document(path)


def test_file_without_text_is_reported(tmp_path):
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[]]))
    with pytest.raises(ValueError, match="no text found"):
        read_document(path)


def test_missing_file_is_not_called_damaged(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_document(tmp_path / "missing.docx")


def test_file_without_permission_is_not_called_damaged(tmp_path, monkeypatch):
    def refuse(path):
        raise PermissionError("no permission")

    monkeypatch.setattr(readers, "read_docx", refuse)
    path = tmp_path / "test.docx"
    path.write_bytes(b"content")
    with pytest.raises(PermissionError):
        read_document(path)


def test_too_large_file_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(readers, "MAX_FILE_SIZE", 10)
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "text")]]))
    with pytest.raises(ValueError, match="too large"):
        read_document(path)


def test_too_many_pages_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(readers, "MAX_PAGES", 2)
    path = tmp_path / "test.pdf"
    path.write_bytes(make_pdf([[(10, "text")]] * 3))
    with pytest.raises(ValueError, match="too many pages"):
        read_document(path)


def add_to_zip(path, name, content):
    with zipfile.ZipFile(path, "a", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, content)


@pytest.mark.parametrize("name", ["word/bomb.xml", "word/bomb.png"])
def test_zip_bomb_is_refused(tmp_path, word, name):
    path = tmp_path / "test.docx"
    word.save(path)
    add_to_zip(path, name, b" " * (docx_reader.MAX_UNPACKED_TEXT_SIZE + 1))
    assert path.stat().st_size < 1_000_000
    with pytest.raises(ValueError, match="too large when unpacked"):
        read_document(path)


def test_wrong_size_in_a_zip_bomb_does_not_fill_the_memory(tmp_path, word):
    path = tmp_path / "test.docx"
    word.save(path)
    size = 40_000_000
    bomb = b" " * size
    with pytest.warns(UserWarning, match="Duplicate name"):
        add_to_zip(path, "word/styles.xml", bomb)
    # Claim that it unpacks to 100 bytes only, with a checksum that fits.
    data = path.read_bytes()
    for true, false in [
        (size, 100),
        (zlib.crc32(bomb), zlib.crc32(bomb[:100])),
    ]:
        data = data.replace(struct.pack("<L", true), struct.pack("<L", false))
    path.write_bytes(data)

    tracemalloc.start()
    try:
        with pytest.raises(ValueError, match="may be damaged"):
            read_document(path)
        assert tracemalloc.get_traced_memory()[1] < size / 4
    finally:
        tracemalloc.stop()


def test_unusual_compression_is_refused(tmp_path, word):
    path = tmp_path / "test.docx"
    word.save(path)
    with zipfile.ZipFile(path, "a", zipfile.ZIP_BZIP2) as archive:
        archive.writestr("word/extra.xml", "text")
    with pytest.raises(ValueError, match="unusual way"):
        read_document(path)


def test_pictures_have_their_own_limit(tmp_path, word, monkeypatch):
    word.add_paragraph("Text")
    path = tmp_path / "test.docx"
    word.save(path)
    add_to_zip(path, "word/media/photo.png", b"\x89PNG" + b" " * 3_000_000)

    monkeypatch.setattr(docx_reader, "MAX_UNPACKED_TEXT_SIZE", 1_000_000)
    assert read_document(path).text == "Text\n"

    monkeypatch.setattr(docx_reader, "MAX_UNPACKED_SIZE", 2_000_000)
    with pytest.raises(ValueError, match="too large when unpacked"):
        read_document(path)
