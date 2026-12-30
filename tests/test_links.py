"""Tests for the addresses behind links, and for the descriptions of tables."""

import time

import docx
import pytest
from docx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from zambeel import docx_reader
from zambeel.documents import UnreadableFile
from zambeel.links import read_command, show_address
from zambeel.readers import read_document

PAGE = "https://example.com/pay"
VML = 'xmlns:v="urn:schemas-microsoft-com:vml"'


def text(words):
    return f'<w:r><w:t xml:space="preserve">{words}</w:t></w:r>'


def mark(kind):
    return f'<w:r><w:fldChar w:fldCharType="{kind}"/></w:r>'


def make_field(command, shown):
    command = f"<w:r><w:instrText>{command}</w:instrText></w:r>"
    return mark("begin") + command + mark("separate") + shown + mark("end")


def add_paragraph(container, content):
    names = nsdecls("w", "r", "a", "wp")
    paragraph = parse_xml(f"<w:p {names}>{content}</w:p>")
    container.paragraphs[-1]._p.addnext(paragraph)


def add_address(part, address=PAGE):
    return part.relate_to(address, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)


@pytest.fixture
def word():
    word = docx.Document()
    word.add_paragraph("Start.")
    return word


@pytest.fixture
def read(tmp_path):
    def save_and_read(word):
        word.save(tmp_path / "test.docx")
        return read_document(tmp_path / "test.docx")

    return save_and_read


@pytest.mark.parametrize(
    "address, words, place, expected",
    [
        (PAGE, "Pay here", "", f"Pay here ({PAGE})"),
        (PAGE, "Pay here", "costs", f"Pay here ({PAGE}#costs)"),
        ("mailto:a@example.com", "Write to us", "", "Write to us (a@example.com)"),
        # The text already shows it.
        (PAGE, PAGE, "", PAGE),
        ("https://www.example.com/", "example.com", "", "example.com"),
        # Word makes this link itself.
        ("http://www.example.com/", "www.example.com", "", "www.example.com"),
        ("mailto:a@example.com", "Mail: a@example.com", "", "Mail: a@example.com"),
        # The text shows another address, which can be a fraud.
        (PAGE, "https://bank.com", "", f"https://bank.com ({PAGE})"),
    ],
)
def test_address_behind_a_link_is_read(word, read, address, words, place, expected):
    link = add_address(word.part, address)
    place = place and f'w:anchor="{place}"'
    content = f'<w:hyperlink r:id="{link}" {place}>{text(words)}</w:hyperlink>'
    add_paragraph(word, content + text(" now."))
    document = read(word)
    assert document.text == f"Start.\n{expected} now.\n"
    assert document.warnings == ()


def test_link_inside_the_same_file_adds_nothing(word, read):
    link = f'<w:hyperlink w:anchor="chapter2">{text("Chapter 2")}</w:hyperlink>'
    add_paragraph(word, link + make_field(' HYPERLINK \\l "_Toc1" ', text(", page 3")))
    assert read(word).text == "Start.\nChapter 2, page 3\n"


def link_to(part, words, address=PAGE):
    link = add_address(part, address)
    return f'<w:hyperlink r:id="{link}">{text(words)}</w:hyperlink>'


def test_link_in_several_elements_shows_its_address_once(word, read):
    middle = '<w:bookmarkStart w:id="1" w:name="B"/><w:bookmarkEnd w:id="1"/>'
    first, second = link_to(word.part, "Pay he"), link_to(word.part, "re")
    other = link_to(word.part, "Help", "https://example.com/help")
    add_paragraph(word, first + middle + second + other + text(" ") + first)
    help_link = "Help (https://example.com/help)"
    assert read(word).text == (
        f"Start.\nPay here ({PAGE}){help_link} Pay he ({PAGE})\n"
    )


def test_link_in_a_footnote_uses_the_list_of_the_footnotes(word, read):
    names = nsdecls("w", "r")
    note = f'<w:footnote w:id="5"><w:p><w:hyperlink r:id="rId1">{text("Pay")}'
    note = f"<w:footnotes {names}>{note}</w:hyperlink></w:p></w:footnote></w:footnotes>"
    kind = CONTENT_TYPE.WML_FOOTNOTES
    part = Part(PackURI("/word/footnotes.xml"), kind, note.encode(), word.part.package)
    assert add_address(part, "https://example.com/note") == "rId1"
    word.part.relate_to(part, RELATIONSHIP_TYPE.FOOTNOTES)
    add_paragraph(word, text("Rent") + '<w:r><w:footnoteReference w:id="5"/></w:r>')
    assert read(word).text == "Start.\nRent\nPay (https://example.com/note)\n"


def test_link_without_an_entry_in_the_list_is_no_problem(word, read):
    add_paragraph(word, f'<w:hyperlink r:id="rId99">{text("Pay")}</w:hyperlink>')
    assert read(word).text == "Start.\nPay\n"


@pytest.mark.parametrize(
    "command, address",
    [
        (f'HYPERLINK "{PAGE}"', PAGE),
        (f" hyperlink {PAGE} ", PAGE),
        (f'HYPERLINK "{PAGE}" \\l "costs" \\o "A tip"', f"{PAGE}#costs"),
        (f'HYPERLINK \\n \\t "_blank" "{PAGE}"', PAGE),
        ('HYPERLINK "C:\\\\files\\\\a.pdf"', "C:\\files\\a.pdf"),
        ('HYPERLINK \\l "chapter"', ""),
        ("HYPERLINK", ""),
        ("PAGE", ""),
        ("", ""),
    ],
)
def test_command_of_a_field_is_understood(command, address):
    assert read_command(command) == address


def test_field_with_an_address_is_read(word, read):
    command = f' HYPERLINK "{PAGE}" '.replace('"', "&quot;")
    add_paragraph(word, make_field(command, text("Pay here")) + text(" now."))
    simple = f'<w:fldSimple w:instr="{command}">{text("Pay")}</w:fldSimple>'
    add_paragraph(word, simple)
    assert read(word).text == f"Start.\nPay here ({PAGE}) now.\nPay ({PAGE})\n"


def test_command_in_several_pieces_is_read(word, read):
    pieces = ("HYPER", "LINK ", "&quot;https://exam", "ple.com/pay&quot;")
    command = "</w:instrText></w:r><w:r><w:instrText>".join(pieces)
    add_paragraph(word, make_field(command, text("Pay here")))
    assert read(word).text == f"Start.\nPay here ({PAGE})\n"


@pytest.mark.parametrize("tag", ["w:instrText", "w:t"])
def test_address_from_a_field_inside_the_command_is_read(word, read, tag):
    """Word writes this for a letter to many people, with a link for each."""
    result = f"<w:r><{tag}>{PAGE}</{tag}></w:r>"
    inner = make_field("MERGEFIELD Url", result)
    command = "<w:r><w:instrText>HYPERLINK &quot;</w:instrText></w:r>"
    end = "<w:r><w:instrText>&quot;</w:instrText></w:r>"
    outer = mark("begin") + command + inner + end + mark("separate")
    add_paragraph(word, outer + text("Pay here") + mark("end"))
    # Normal text is always read, also inside a command, so that none is lost.
    extra = PAGE if tag == "w:t" else ""
    assert read(word).text == f"Start.\n{extra}Pay here ({PAGE})\n"


def test_link_inside_the_command_of_another_field_is_not_shown(word, read):
    condition = "<w:r><w:instrText>IF 1 = 2 </w:instrText></w:r>"
    hidden = f"<w:r><w:instrText>HYPERLINK {PAGE}</w:instrText></w:r>"
    hidden = mark("begin") + hidden + mark("end")
    content = mark("begin") + condition + hidden + mark("separate") + text("No link")
    add_paragraph(word, content + mark("end"))
    assert read(word).text == "Start.\nNo link\n"


def test_table_of_contents_gets_no_addresses(word, read):
    page = make_field("PAGEREF _Toc1 \\h", text("3"))
    lines = [
        make_field('HYPERLINK \\l "_Toc1"', text(f"{name} ") + page)
        for name in ("Rent", "Pets")
    ]
    command = '<w:r><w:instrText>TOC \\o "1-3" \\h</w:instrText></w:r>'
    add_paragraph(word, mark("begin") + command + mark("separate") + lines[0])
    add_paragraph(word, lines[1])
    add_paragraph(word, mark("end"))
    assert read(word).text == "Start.\nRent 3\nPets 3\n"


def test_field_over_two_paragraphs_and_damaged_fields(word, read):
    start, end = make_field(f"HYPERLINK {PAGE}", text("Pay") + "|").split("|")
    add_paragraph(word, start)
    add_paragraph(word, text("here") + end)
    add_paragraph(word, mark("end") + mark("begin") + text("Last"))
    assert read(word).text == f"Start.\nPay\nhere ({PAGE})\nLast\n"


def test_links_of_a_header_and_a_picture_are_read(word, read):
    header = word.sections[0].header
    link = add_address(header.part, "https://example.com/header")
    # Each part has its own list, so the same name can mean another address.
    content = f'<w:hyperlink r:id="{link}">{text("Top")}</w:hyperlink>'
    add_paragraph(header, content)
    click = f'<a:hlinkClick r:id="{add_address(word.part)}"/>'
    details = f'<wp:docPr id="1" name="P">{click}</wp:docPr>'
    add_paragraph(
        word, f"<w:r><w:drawing><wp:inline>{details}</wp:inline></w:drawing></w:r>"
    )
    old = f'<w:r><w:pict><v:shape {VML} href="{PAGE}/old"/></w:pict></w:r>'
    add_paragraph(word, old)
    assert read(word).text == (
        f"Top (https://example.com/header)\nStart.\n({PAGE})\n({PAGE}/old)\n"
    )


def test_links_in_a_group_of_pictures_are_read_once(word, read):
    def details(name, address):
        link = f'<a:hlinkClick r:id="{add_address(word.part, address)}"/>'
        return f'<{name} id="1" name="P">{link}</{name}>'

    same = details("wp:docPr", PAGE) + details("a:cNvPr", PAGE)
    other = details("a:cNvPr", f"{PAGE}/2")
    drawing = f"<w:drawing><wp:inline>{same}{other}</wp:inline></w:drawing>"
    add_paragraph(word, f"<w:r>{drawing}{drawing}</w:r>")
    once = f"({PAGE}) ({PAGE}/2)"
    assert read(word).text == f"Start.\n{once} {once}\n"


@pytest.mark.parametrize("has_settings", [True, False])
def test_line_break_in_a_link_of_a_pasted_shape(word, read, has_settings):
    link = f'<a:rPr><a:hlinkClick r:id="{add_address(word.part)}"/></a:rPr>'
    first, second = (f"<a:r>{link}<a:t>{t}</a:t></a:r>" for t in ("Pay", "here"))
    line_break = f"<a:br>{link if has_settings else ''}</a:br>"
    shape = f"<a:txBody><a:p>{first}{line_break}{second}</a:p></a:txBody>"
    add_paragraph(word, f"<w:r><w:drawing>{shape}</w:drawing></w:r>")
    assert read(word).text == f"Start.\nPay\nhere ({PAGE})\n"


def test_link_in_a_pasted_shape_is_read_once(word, read):
    link = f'<a:rPr><a:hlinkClick r:id="{add_address(word.part)}"/></a:rPr>'
    runs = "".join(
        f"<a:r>{settings}<a:t>{words}</a:t></a:r>"
        for settings, words in ((link, "Pay "), (link, "here"), ("", " now."))
    )
    shape = f"<a:txBody><a:p>{runs}</a:p><a:p><a:r>{link}<a:t>End</a:t></a:r></a:p>"
    add_paragraph(word, f"<w:r><w:drawing>{shape}</a:txBody></w:drawing></w:r>")
    assert read(word).text == f"Start.\nPay here ({PAGE}) now.\nEnd ({PAGE})\n"


def test_long_address_for_many_links_does_not_fill_the_memory(word, read, monkeypatch):
    monkeypatch.setattr(docx_reader, "MAX_TEXT_LENGTH", 100_000)
    link = add_address(word.part, PAGE + "x" * 20_000)
    link = f'<w:hyperlink r:id="{link}">{text("Pay")}</w:hyperlink>'
    add_paragraph(word, (link + text(" or ")) * 20)
    with pytest.raises(UnreadableFile, match="too much text"):
        read(word)


def test_many_nested_fields_with_a_long_text_are_no_problem(word, read):
    command = f"<w:r><w:instrText>HYPERLINK {PAGE}</w:instrText></w:r>"
    long = text("x" * 1_000_000)
    content = (mark("begin") + command) * 3_000 + long + text(PAGE)
    add_paragraph(word, content + mark("end") * 3_000)
    start = time.monotonic()
    read(word)
    assert time.monotonic() - start < 20


def test_many_links_around_many_short_words_are_no_problem(word, read):
    opened = f"HYPERLINK {PAGE}</w:instrText></w:r>{mark('separate')}"
    opened = f"{mark('begin')}<w:r><w:instrText>{opened}"
    words = text("a " * 1_000) + mark("end")
    add_paragraph(word, opened * 5_000 + words * 5_000)
    start = time.monotonic()
    read(word)
    assert time.monotonic() - start < 20


def test_damaged_field_causes_a_warning(word, read):
    add_paragraph(word, mark("begin") + text("Rent"))
    add_paragraph(word, make_field(f"HYPERLINK {PAGE}", text("Pay here")))
    document = read(word)
    assert document.text == "Start.\nRent\nPay here\n"
    (warning,) = document.warnings
    assert warning == "contains damaged fields, so addresses of links may be missing"


def test_open_fields_and_many_paragraphs_are_no_problem(word, read):
    add_paragraph(word, mark("begin") * 50_000)
    body = word.element.body
    for _ in range(50_000):
        body.insert(1, body.makeelement(docx_reader.PARAGRAPH))
    start = time.monotonic()
    read(word)
    assert time.monotonic() - start < 20


@pytest.mark.parametrize(
    "address, shown",
    [
        (PAGE, "https://example.com/pay2"),
        ("https://bank.com/login", "mybank.com/login"),
        ("https://bank.com", "bank.com.evil.net"),
        ("https://bank.com", "ban k.com"),
        ("https://bank.com", "https://evil.net/bank.com"),
        ("https://bank.com", "a@bank.com"),
    ],
)
def test_similar_address_does_not_count_as_shown(address, shown):
    assert show_address(address, shown) == f" ({address})"


def test_place_in_the_same_file_is_not_an_address():
    assert show_address("#Costs", "Costs") == ""


def test_address_that_people_write_differently_is_not_repeated():
    assert show_address("HTTPS://Example.com/Pay/", "(see example.com/pay).") == ""


@pytest.mark.parametrize("columns", [1, 2])
def test_title_and_description_of_a_table_are_read(word, read, columns):
    table = word.add_table(1, columns)
    table.cell(0, 0).text = "Rent"
    for name, value in (("tblDescription", "In euros"), ("tblCaption", "Costs")):
        setting = f'<w:{name} {nsdecls("w")} w:val="{value}"/>'
        table._tbl.tblPr.append(parse_xml(setting))
    end = " | " if columns == 2 else ""
    assert read(word).text == f"Start.\nCosts\nIn euros\nRent{end}\n"
