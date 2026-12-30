"""Tests for warnings about the parts of Word files that cannot be read yet."""

import time

import docx
import pytest
from docx.oxml import parse_xml

from zambeel import cli
from zambeel.answers import FakeLanguageModel
from zambeel.config import Config
from zambeel.documents import UnreadableFile
from zambeel.embeddings import FakeEmbedder
from zambeel.readers import read_document

OPEN_XML = "http://schemas.openxmlformats.org"
NAMESPACES = {
    "w": f"{OPEN_XML}/wordprocessingml/2006/main",
    "wp": f"{OPEN_XML}/drawingml/2006/wordprocessingDrawing",
    "a": f"{OPEN_XML}/drawingml/2006/main",
    "pic": f"{OPEN_XML}/drawingml/2006/picture",
    "c": f"{OPEN_XML}/drawingml/2006/chart",
    "cx": "http://schemas.microsoft.com/office/drawing/2014/chartex",
    "dgm": f"{OPEN_XML}/drawingml/2006/diagram",
    "mc": f"{OPEN_XML}/markup-compatibility/2006",
    "r": f"{OPEN_XML}/officeDocument/2006/relationships",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "v": "urn:schemas-microsoft-com:vml",
    "o": "urn:schemas-microsoft-com:office:office",
}
CHART = '<c:chart r:id="rId9"/>'
WINGDINGS = '<a:rPr><a:sym typeface="Wingdings"/></a:rPr>'
DESCRIPTION = "contains a picture description that cannot be read yet"
MARKED = "contains unreadable characters, marked with \ufffd"
BULLETS = "contains checkboxes or unknown bullets in shapes that were not read"
NUMBERS = "contains automatic numbers in shapes that were not read"
FORM = "contains form fields that were not read"
INK = "contains handwriting that cannot be read yet"
DRAWN = "contains a watermark or drawn text that was not read"


def drawing(content="", settings=""):
    return (
        f'<w:drawing><wp:inline><wp:docPr id="1" name="Picture 1" {settings}/>'
        f"<a:graphic><a:graphicData>{content}</a:graphicData></a:graphic>"
        "</wp:inline></w:drawing>"
    )


def shape(text, settings="", font=""):
    return drawing(
        f"<a:txBody><a:p><a:pPr>{settings}</a:pPr>"
        f"<a:r>{font}<a:t>{text}</a:t></a:r></a:p></a:txBody>"
    )


def bullet(character, font=""):
    font = font and f'<a:buFont typeface="{font}"/>'
    return shape("Insured", f'{font}<a:buChar char="{character}"/>')


def old_shape(content="", settings=""):
    return f"<w:pict><v:shape {settings}>{content}</v:shape></w:pict>"


def add_run(parent, content):
    names = " ".join(f'xmlns:{key}="{url}"' for key, url in NAMESPACES.items())
    parent.append(parse_xml(f"<w:r {names}>{content}</w:r>"))


@pytest.fixture
def read(tmp_path):
    """Save a Word file with these contents, and read it with Zambeel."""

    def save_and_read(*contents, text="Text.", place="body"):
        word = docx.Document()
        paragraph = word.add_paragraph(text)
        if place == "header":
            paragraph = word.sections[0].header.paragraphs[0]
        for content in contents:
            add_run(paragraph._p, content)
        path = tmp_path / "report.docx"
        word.save(path)
        return read_document(path)

    return save_and_read


@pytest.mark.parametrize("place", ["body", "header"])
@pytest.mark.parametrize(
    "content, warning",
    [
        (drawing(CHART), "contains a chart that cannot be read yet"),
        (
            drawing('<cx:chart r:id="rId9"/>'),
            "contains a chart that cannot be read yet",
        ),
        (
            drawing('<dgm:relIds r:dm="rId9"/>'),
            "contains a diagram that cannot be read yet",
        ),
        (drawing(settings='descr="Rent table"'), DESCRIPTION),
        (drawing(settings='title="Rent table"'), DESCRIPTION),
        (old_shape(settings='alt="Rent table"'), DESCRIPTION),
        (shape("Pay", '<a:buAutoNum type="arabicPeriod"/>'), NUMBERS),
        (bullet("þ", "Wingdings"), BULLETS),
        (shape("Loyer à Paris", font=WINGDINGS), MARKED),
        ('<w:object><w:control r:id="rId9"/></w:object>', FORM),
        (drawing('<w14:contentPart r:id="rId9"/>'), INK),
        (old_shape('<o:ink i="AAAA"/>'), INK),
        (
            '<w:object><o:OLEObject ProgID="Excel.Sheet.12" r:id="rId9"/></w:object>',
            "contains an embedded file that cannot be read yet",
        ),
        (old_shape('<v:textpath string="DRAFT"/>'), DRAWN),
    ],
)
def test_unread_part_causes_a_warning(read, content, warning, place):
    assert read(content, place=place).warnings == (warning,)


def test_several_parts_are_counted(read):
    descriptions = [drawing(settings=f'descr="Picture {n}"') for n in range(12)]
    document = read(drawing(CHART), drawing(CHART), *descriptions)
    assert document.warnings == (
        "contains 2 charts that cannot be read yet",
        "contains 12 picture descriptions that cannot be read yet",
    )


def picture(description):
    return f'<pic:pic><pic:cNvPr id="2" name="P" descr="{description}"/></pic:pic>'


@pytest.mark.parametrize("repeated", ["Rent table", "C:\\old\\table.png"])
def test_description_that_is_stored_twice_counts_once(read, repeated):
    document = read(drawing(picture(repeated), 'descr="Rent table"'))
    assert document.warnings == (DESCRIPTION,)


def test_every_described_picture_counts(read):
    logo = drawing(settings='descr="Logo"')
    group = drawing(picture("Left") + picture("Right"))
    (warning,) = read(logo, logo, group).warnings
    assert warning == "contains 4 picture descriptions that cannot be read yet"


@pytest.mark.parametrize(
    "content",
    [
        drawing(),
        drawing(settings='descr=" "'),
        old_shape('<v:textpath on="t"/>', 'alt=""'),
        shape("Text"),
        "<!-- A comment in the code. -->",
        # A second copy for old programs.
        "<mc:AlternateContent><mc:Fallback>"
        + old_shape(settings='alt="Rent table"')
        + "</mc:Fallback></mc:AlternateContent>",
    ],
)
def test_nothing_unread_causes_no_warning(read, content):
    assert read(content).warnings == ()


def test_deleted_chart_causes_no_warning_about_it(tmp_path):
    word = docx.Document()
    paragraph = word.add_paragraph("Text.")._p
    deleted = paragraph.makeelement(f"{{{NAMESPACES['w']}}}del")
    paragraph.append(deleted)
    add_run(deleted, drawing(CHART))
    word.save(tmp_path / "report.docx")
    (warning,) = read_document(tmp_path / "report.docx").warnings
    assert "tracked changes" in warning


@pytest.mark.parametrize(
    "settings, content",
    [("w:trPr", "<w:del/>"), ("w:tcPr", "<w:cellDel/>")],
    ids=["row", "cell"],
)
def test_chart_in_a_deleted_part_of_a_table_does_not_count(tmp_path, settings, content):
    word = docx.Document()
    word.add_paragraph("Text.")
    cell = word.add_table(1, 1).cell(0, 0)
    add_run(cell.paragraphs[0]._p, drawing(CHART))
    names = f'xmlns:w="{NAMESPACES["w"]}"'
    end = settings.split(":")[1]
    parent = cell._tc if end == "tcPr" else cell._tc.getparent()
    parent.insert(0, parse_xml(f"<{settings} {names}>{content}</{settings}>"))
    word.save(tmp_path / "report.docx")
    warnings = read_document(tmp_path / "report.docx").warnings
    assert not any("chart" in warning for warning in warnings)


def test_new_chart_with_a_picture_for_old_programs_counts_once(read):
    chart = drawing('<cx:chart r:id="rId9"/>')
    picture_of_it = drawing(settings='descr="A chart"')
    document = read(
        f"<mc:AlternateContent><mc:Choice Requires='cx'>{chart}</mc:Choice>"
        f"<mc:Fallback>{picture_of_it}</mc:Fallback></mc:AlternateContent>"
    )
    assert document.warnings == ("contains a chart that cannot be read yet",)


def test_watermark_in_the_form_that_word_writes(read):
    document = read(
        '<w:pict><v:shapetype id="_x0000_t136"><v:textpath on="t" fitshape="t"/>'
        '</v:shapetype><v:shape id="PowerPlusWaterMarkObject1" type="#_x0000_t136">'
        '<v:textpath style="font-size:1pt" string="DRAFT"/></v:shape></w:pict>',
        place="header",
    )
    assert document.warnings == (DRAWN,)


@pytest.mark.parametrize("name", ["defPPr", "lvl1pPr", "lvl9pPr"])
def test_bullet_of_a_list_level_causes_a_warning(read, name):
    settings = '<a:buFont typeface="Wingdings"/><a:buChar char="þ"/>'
    level = f"<a:{name}>{settings}</a:{name}>"
    text = "<a:p><a:r><a:t>Insured</a:t></a:r></a:p>"
    style = f"<a:lstStyle>{level}</a:lstStyle>"
    document = read(drawing(f"<a:txBody>{style}{text}</a:txBody>"))
    assert document.warnings == (BULLETS,)


def test_very_many_bullets_are_no_problem(read):
    # With one search for each bullet, this takes about 3 minutes.
    bullets = '<a:buChar char="•"/>' * 200_000
    start = time.monotonic()
    assert read(shape("Text", bullets)).warnings == ()
    assert time.monotonic() - start < 30


@pytest.mark.parametrize(
    "character, font, warns",
    [
        ("•", "Arial", False),
        ("o", "Courier New", False),
        ("§", "Wingdings", False),
        ("Ø", "Wingdings", False),
        ("ü", "Wingdings", True),
        ("\uf0fe", "Wingdings", True),
        ("☑", "", True),
        ("√", "Arial", True),
        ("x", "Arial", True),
        ("■", "Arial", True),
        ("①", "", True),
        # A tick in this font.
        ("4", "Monotype Sorts", True),
        # Unknown symbols, and a word.
        ("(", "Wingdings", True),
        ("þ", "", True),
        ("\uf0fe", "", True),
        ("Note:", "Arial", True),
    ],
)
def test_only_bullets_that_can_say_something_cause_a_warning(
    read, character, font, warns
):
    assert read(bullet(character, font)).warnings == ((BULLETS,) if warns else ())


@pytest.mark.parametrize(
    "text, font, expected, warns",
    [
        ("Loyer à Paris", WINGDINGS, "Loyer \ufffd Paris", True),
        ("Loyer à Paris", "", "Loyer à Paris", False),
        ("Kündigung", WINGDINGS, "Kündigung", False),
        # This number can only be a symbol.
        ("Yes \uf0fc", WINGDINGS, "Yes ✓", False),
        ("ü", '<a:rPr><a:latin typeface="Wingdings"/></a:rPr>', "✓", False),
    ],
)
def test_letter_that_can_be_a_symbol_is_marked(read, text, font, expected, warns):
    document = read(shape(text, font=font))
    assert document.text == f"Text.\n{expected}\n"
    assert document.warnings == ((MARKED,) if warns else ())


def test_letter_after_a_split_word_is_marked(read):
    pieces = "".join(
        f"<a:r>{WINGDINGS}<a:t>{text}</a:t></a:r>" for text in ("Men", "ü")
    )
    document = read(drawing(f"<a:txBody><a:p>{pieces}</a:p></a:txBody>"))
    assert document.text == "Text.\nMen\ufffd\n"
    assert document.warnings == (MARKED,)


def test_file_with_only_a_chart_says_why_it_has_no_text(read):
    with pytest.raises(UnreadableFile, match="no text found: contains a chart"):
        read(drawing(CHART), text="")


def test_warning_is_shown_on_import_search_and_ask(read, tmp_path, monkeypatch, capsys):
    read(drawing(CHART), text="The rent is 900 euros.")
    monkeypatch.setattr(cli, "load_config", lambda path: Config())
    monkeypatch.setattr(cli, "database_path", lambda: tmp_path / "data" / "z.db")
    monkeypatch.setattr(cli, "OllamaEmbedder", lambda name: FakeEmbedder())
    monkeypatch.setattr(cli, "OllamaLanguageModel", lambda name: FakeLanguageModel())
    path = str(tmp_path / "report.docx")
    for command in (["import", path], ["search", "rent"], ["ask", "rent"]):
        monkeypatch.setattr("sys.argv", ["zambeel", *command])
        cli.main()
        output = capsys.readouterr().out
        assert "report.docx contains a chart that cannot be read yet" in output
