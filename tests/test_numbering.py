"""Tests for the numbers and bullets that Word creates itself."""

import html
import re
import tracemalloc
from pathlib import Path

import docx
import docx.enum.style
import pytest
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from zambeel import docx_reader
from zambeel.documents import UNREADABLE, UnreadableFile
from zambeel.readers import read_document

FIXTURES = Path(__file__).parent / "fixtures"
PARAGRAPH_STYLE = docx.enum.style.WD_STYLE_TYPE.PARAGRAPH


@pytest.fixture
def word():
    """A Word document without any list rules."""
    word = docx.Document()
    rules = word.part.numbering_part.element
    for rule in list(rules):
        rules.remove(rule)
    return word


@pytest.fixture
def read(tmp_path):
    def save_and_read(word):
        path = tmp_path / "test.docx"
        word.save(path)
        return read_document(path)

    return save_and_read


def level(index, kind, pattern, start=1, extra=""):
    return (
        f'<w:lvl w:ilvl="{index}"><w:start w:val="{start}"/>'
        f'<w:numFmt w:val="{kind}"/>{extra}<w:lvlText w:val="{pattern}"/></w:lvl>'
    )


def add_rules(word, *levels, key=1):
    """Add a definition, and a list with the same number that uses it."""
    add_xml(word, f'<w:abstractNum w:abstractNumId="{key}"', "".join(levels))
    add_list(word, key, key)


def add_list(word, key, definition, overrides=""):
    content = f'<w:abstractNumId w:val="{definition}"/>{overrides}'
    add_xml(word, f'<w:num w:numId="{key}"', content)


def add_xml(word, start, content):
    tag = start[1:].split()[0]
    element = parse_xml(f"{start} {nsdecls('w')}>{content}</{tag}>")
    word.part.numbering_part.element.append(element)


def add_item(word, text, index=0, key=1, mark=""):
    paragraph = word.add_paragraph(text)
    set_list(paragraph._p, index, key, mark)
    return paragraph


def set_list(element, index, key, mark=""):
    level_id = "" if index is None else f'<w:ilvl w:val="{index}"/>'
    settings = (
        f"<w:pPr {nsdecls('w')}><w:numPr>{level_id}"
        f'<w:numId w:val="{key}"/></w:numPr>{mark}</w:pPr>'
    )
    for child in parse_xml(settings):
        element.get_or_add_pPr().append(child)


@pytest.mark.parametrize(
    "name, amount", [("gym_membership", 43), ("haftpflichtversicherung", 42)]
)
def test_clause_numbers_match_the_source(name, amount):
    source = (FIXTURES / "sources" / f"{name}.html").read_text(encoding="utf-8")
    expected = []
    for start, items in re.findall(
        r'<ol(?: start="(\d+)")?>(.*?)</ol>', source, re.DOTALL
    ):
        for number, item in enumerate(
            re.findall(r"<li>(.*?)</li>", items, re.DOTALL), start=int(start or 1)
        ):
            text = html.unescape(re.sub("<.*?>", "", item))
            expected.append(f"{number}. {' '.join(text.split())}")
    assert len(expected) == amount

    document = read_document(FIXTURES / f"{name}.docx")
    lines = document.text.splitlines()
    assert [line for line in lines if re.match(r"\d+\. ", line)] == expected
    assert document.warnings == ()


def test_levels_are_combined_and_start_again(word, read):
    add_rules(
        word,
        level(0, "decimal", "%1."),
        level(1, "decimal", "%1.%2"),
        level(2, "lowerLetter", "(%3)"),
    )
    for index in (0, 1, 2, 2, 1, 2, 0, 1):
        add_item(word, "Text", index)
    labels = [line.split()[0] for line in read(word).text.splitlines()]
    assert labels == ["1.", "1.1", "(a)", "(b)", "1.2", "(a)", "2.", "2.1"]


@pytest.mark.parametrize(
    "kind, start, expected",
    [
        ("decimalZero", 9, ["09", "10"]),
        ("lowerLetter", 26, ["z", "aa"]),
        ("upperLetter", 1, ["A", "B"]),
        ("lowerRoman", 3, ["iii", "iv"]),
        ("upperRoman", 1999, ["MCMXCIX", "MM"]),
        ("decimal", 0, ["0", "1"]),
    ],
)
def test_number_formats(word, read, kind, start, expected):
    add_rules(word, level(0, kind, "%1)", start))
    add_item(word, "Text")
    add_item(word, "Text")
    assert read(word).text == "".join(f"{number}) Text\n" for number in expected)


def test_legal_numbering_uses_only_digits(word, read):
    add_rules(
        word,
        level(0, "upperRoman", "%1."),
        level(1, "decimal", "%1.%2", extra="<w:isLgl/>"),
    )
    add_item(word, "Rent")
    add_item(word, "Amount", 1)
    assert read(word).text == "I. Rent\n1.1 Amount\n"


@pytest.mark.parametrize("limit, expected", [(0, "(b)"), (1, "(a)")])
def test_level_can_continue_after_a_higher_one(word, read, limit, expected):
    restart = f'<w:lvlRestart w:val="{limit}"/>'
    add_rules(
        word,
        level(0, "decimal", "%1."),
        level(1, "lowerLetter", "(%2)", extra=restart),
    )
    for index in (0, 1, 0, 1):
        add_item(word, "Text", index)
    assert read(word).text.splitlines()[-1] == f"{expected} Text"


def test_lists_with_one_definition_continue_unless_restarted(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    add_list(word, 2, 1)
    restart = '<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride>'
    add_list(word, 3, 1, restart)
    for key in (1, 2, 3, 3):
        add_item(word, "Text", key=key)
    assert read(word).text == "1. Text\n2. Text\n1. Text\n2. Text\n"


def test_list_can_replace_a_level(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    own = level(0, "upperLetter", "%1:")
    add_list(word, 2, 1, f'<w:lvlOverride w:ilvl="0">{own}</w:lvlOverride>')
    add_item(word, "Text", key=2)
    assert read(word).text == "A: Text\n"


def test_numbers_from_styles_are_part_of_headings(word, read):
    add_rules(
        word,
        level(0, "decimal", "%1", extra='<w:pStyle w:val="Heading1"/>'),
        level(1, "decimal", "%1.%2", extra='<w:pStyle w:val="Heading2"/>'),
    )
    for name in ("Heading 1", "Heading 2"):
        # Word often leaves the level out, because the list names the style.
        set_list(word.styles[name].element, None, 1)
    word.add_heading("Rent", 1)
    word.add_heading("Amount", 2)
    word.add_paragraph("900 euros")

    document = read(word)
    assert document.text == "1 Rent\n1.1 Amount\n900 euros\n"
    assert document.heading_at(document.text.index("900")) == "1.1 Amount"


def test_paragraph_can_switch_off_the_number_of_its_style(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    style = word.styles.add_style("Clause", PARAGRAPH_STYLE)
    set_list(style.element, 0, 1)
    word.add_paragraph("First", style=style)
    set_list(word.add_paragraph("Between", style=style)._p, 0, 0)
    word.add_paragraph("Second", style=style)
    assert read(word).text == "1. First\nBetween\n2. Second\n"


def test_list_rules_can_come_from_a_list_style(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    style = word.styles.add_style("Clauses", docx.enum.style.WD_STYLE_TYPE.LIST)
    set_list(style.element, None, 1)
    link = '<w:numStyleLink w:val="Clauses"/>'
    add_xml(word, '<w:abstractNum w:abstractNumId="2"', link)
    add_list(word, 2, 2)
    add_item(word, "Text", key=2)
    assert read(word).text == "1. Text\n"


@pytest.mark.parametrize(
    "font, bullet, expected",
    [
        ("Symbol", "\uf0b7", "•"),
        ("Courier New", "o", "•"),
        ("Arial", "-", "•"),
        ("Wingdings", "\uf0d8", "•"),
        ("Wingdings", "\uf0fe", "☑"),
        ("Wingdings", "\uf0a8", "☐"),
        ("Arial", "☒", "☒"),
        ("Arial", "Note:", "Note:"),
        ("Arial", "√", "√"),
        ("Symbol", "\uf0d6", "√"),
        ("Arial", "x", "x"),
        ("Arial", "■", "■"),
        ("Webdings", "\uf061", UNREADABLE),
    ],
)
def test_bullets_keep_their_meaning(word, read, font, bullet, expected):
    fonts = f'<w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}"/></w:rPr>'
    rule = level(0, "bullet", bullet).replace("</w:lvl>", f"{fonts}</w:lvl>")
    add_rules(word, rule)
    add_item(word, "Pets allowed")
    document = read(word)
    assert document.text == f"{expected} Pets allowed\n"
    assert bool(document.warnings) == (expected == UNREADABLE)


@pytest.mark.parametrize(
    "rule, index, key",
    [
        (level(0, "decimal", "%1."), 0, 99),
        (level(0, "decimal", "%1."), 5, 1),
        (level(0, "decimal", "%1."), "wrong", 1),
        (level(0, "decimal", "%1.", start="wrong"), 0, 1),
        (level(0, "decimal", "%1.", start="9" * 5000), 0, 1),
        (level(0, "decimal", "%1" * 5000), 0, 1),
        (level(0, "chicago", "%1"), 0, 1),
        (level(0, "lowerRoman", "%1", start=1_000_000_000), 0, 1),
        (level(0, "lowerLetter", "%1", start=1_000_000_000), 0, 1),
        (level(0, "lowerLetter", "%1" * 127, start=780), 0, 1),
        (level(1, "decimal", "%1.%2"), 1, 1),
    ],
    ids=[
        "no list",
        "no level",
        "wrong level",
        "wrong start",
        "huge start",
        "long pattern",
        "rare format",
        "huge Roman number",
        "huge letter",
        "long label",
        "level above does not exist",
    ],
)
def test_unknown_number_is_marked(word, read, rule, index, key):
    add_rules(word, rule)
    add_item(word, "Text", index, key)
    document = read(word)
    assert document.text == f"{UNREADABLE} Text\n"
    assert "automatic numbers" in document.warnings[0]


def test_format_inside_a_wrapper_is_not_taken_for_digits(word, read):
    compatibility = "http://schemas.openxmlformats.org/markup-compatibility/2006"
    wrapped = (
        f'<mc:AlternateContent xmlns:mc="{compatibility}"><mc:Choice Requires="w14">'
        '<w:numFmt w:val="custom" w:format="001, 002"/></mc:Choice>'
        '<mc:Fallback><w:numFmt w:val="decimal"/></mc:Fallback></mc:AlternateContent>'
    )
    rule = level(0, "decimal", "%1.")
    add_rules(word, rule.replace('<w:numFmt w:val="decimal"/>', wrapped))
    add_item(word, "Text")
    assert read(word).text == f"{UNREADABLE} Text\n"


def test_list_styles_that_refer_to_each_other_are_not_a_problem(word, read):
    style = word.styles.add_style("Clauses", docx.enum.style.WD_STYLE_TYPE.LIST)
    set_list(style.element, None, 1)
    add_rules(word, '<w:numStyleLink w:val="Clauses"/>')
    add_item(word, "Text")
    assert read(word).text == f"{UNREADABLE} Text\n"


def test_empty_paragraph_is_counted_but_adds_no_line(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    for text in ("First", "", "Third"):
        add_item(word, text)
    assert read(word).text == "1. First\n3. Third\n"


def test_deleted_paragraph_is_not_counted(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    add_item(word, "First")
    deleted = add_item(word, "Deleted", mark="<w:rPr><w:del/></w:rPr>")
    run = deleted.runs[0]._r
    run.addprevious(parse_xml(f"<w:del {nsdecls('w')}/>"))
    run.getprevious().append(run)
    add_item(word, "Second")
    assert read(word).text == "1. First\n2. Second\n"


def test_joined_paragraphs_have_one_number(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    add_item(word, "Pets need", mark="<w:rPr><w:del/></w:rPr>")
    add_item(word, "consent.")
    add_item(word, "Next")
    assert read(word).text == "1. Pets need\nconsent.\n2. Next\n"


def test_numbers_continue_in_tables(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    add_item(word, "First")
    table = word.add_table(2, 2)
    for row, text in zip(table.rows, ["Rent", "Tax"], strict=True):
        row.cells[0].text = text
        set_list(row.cells[0].paragraphs[0]._p, 0, 1)
        row.cells[1].text = "50"
    add_item(word, "Last")
    assert read(word).text == "1. First\n2. Rent | 50\n3. Tax | 50\n4. Last\n"


def test_text_box_does_not_change_the_numbers_of_the_main_text(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    run = add_item(word, "First").runs[0]._r
    box = parse_xml(f"<w:txbxContent {nsdecls('w')}/>")
    run.append(box)
    box.append(add_item(word, "In the box")._p)
    add_item(word, "Second")
    assert read(word).text == "1. First\n1. In the box\n2. Second\n"


def test_equal_headers_with_numbers_are_read_once(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    word.add_section().header.is_linked_to_previous = False
    for section in word.sections:
        paragraph = section.header.paragraphs[0]
        paragraph.text = "Contract"
        set_list(paragraph._p, 0, 1)
    add_item(word, "First")
    assert read(word).text == "1. Contract\n1. First\n"


@pytest.mark.parametrize(
    "order, expected",
    [
        ((1, 0, 1), ["1.1", "2.", "2.1"]),
        ((0, 2, 1), ["1.", "1.1.1", "1.2"]),
    ],
)
def test_levels_that_were_left_out_cause_a_warning(word, read, order, expected):
    add_rules(
        word,
        level(0, "decimal", "%1."),
        level(1, "decimal", "%1.%2"),
        level(2, "decimal", "%1.%2.%3"),
    )
    for index in order:
        add_item(word, "Text", index)
    document = read(word)
    assert document.text == "".join(f"{number} Text\n" for number in expected)
    assert "may differ from Word" in document.warnings[0]


def test_level_that_is_not_shown_causes_no_warning(word, read):
    add_rules(word, level(0, "decimal", "%1."), level(1, "lowerLetter", "(%2)"))
    add_item(word, "Text", 1)
    document = read(word)
    assert document.text == "(a) Text\n"
    assert document.warnings == ()


def test_restart_can_be_on_a_deeper_level(word, read):
    add_rules(word, level(0, "decimal", "%1."), level(1, "decimal", "%1.%2"))
    restart = '<w:lvlOverride w:ilvl="1"><w:startOverride w:val="5"/></w:lvlOverride>'
    add_list(word, 2, 1, restart)
    for index, key in ((0, 1), (1, 1), (1, 2), (1, 2)):
        add_item(word, "Text", index, key)
    assert read(word).text == "1. Text\n1.1 Text\n1.5 Text\n1.6 Text\n"


def test_level_can_start_again_only_after_the_first(word, read):
    restart = '<w:lvlRestart w:val="1"/>'
    add_rules(
        word,
        level(0, "decimal", "%1."),
        level(1, "decimal", "%2."),
        level(2, "lowerLetter", "(%3)", extra=restart),
    )
    for index in (0, 1, 2, 1, 2, 0, 1, 2):
        add_item(word, "Text", index)
    labels = [line.split()[0] for line in read(word).text.splitlines()]
    assert labels == ["1.", "1.", "(a)", "2.", "(b)", "2.", "1.", "(a)"]


def test_style_supplies_what_the_paragraph_leaves_out(word, read):
    add_rules(word, level(0, "decimal", "%1."), level(1, "lowerLetter", "(%2)"))
    add_list(word, 2, 1)
    style = word.styles.add_style("Clause", PARAGRAPH_STYLE)
    set_list(style.element, 1, 1)
    only_level = word.add_paragraph("Only level", style=style)
    settings = f'<w:numPr {nsdecls("w")}><w:ilvl w:val="0"/></w:numPr>'
    only_level._p.get_or_add_pPr().append(parse_xml(settings))
    set_list(word.add_paragraph("Only list", style=style)._p, None, 2)
    assert read(word).text == "1. Only level\n(a) Only list\n"


def test_number_can_come_from_the_default_style(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    set_list(word.styles["Normal"].element, 0, 1)
    word.add_paragraph("Text")
    assert read(word).text == "1. Text\n"


def test_different_spelling_of_a_level_is_understood(word, read):
    add_rules(word, level("00", "decimal", "%1."))
    add_item(word, "Text", "00")
    assert read(word).text == "1. Text\n"


def test_rules_without_an_identifier_are_ignored(word, read):
    add_xml(word, "<w:abstractNum", level(0, "decimal", "%1."))
    add_xml(word, "<w:num", '<w:abstractNumId w:val="1"/>')
    word.add_paragraph("Text")
    document = read(word)
    assert document.text == "Text\n"
    assert document.warnings == ()


def test_harmful_rules_do_not_use_much_memory(word, read):
    unused = "".join(f'<w:lvl w:ilvl="{index}"/>' for index in range(9, 5000))
    add_rules(word, level(0, "decimal", "%1."), unused)
    for key in range(2, 302):
        add_list(word, key, 1)
        add_item(word, "Text", key=key)
    tracemalloc.start()
    try:
        assert read(word).text.endswith("300. Text\n")
        assert tracemalloc.get_traced_memory()[1] < 20_000_000
    finally:
        tracemalloc.stop()


def test_note_does_not_separate_joined_paragraphs(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    run = add_item(word, "Pets need", mark="<w:rPr><w:del/></w:rPr>").runs[0]._r
    box = parse_xml(f"<w:txbxContent {nsdecls('w')}/>")
    run.append(box)
    box.append(add_item(word, "Note")._p)
    add_item(word, "consent.")
    add_item(word, "Next")
    assert read(word).text == "1. Pets need\n1. Note\nconsent.\n2. Next\n"


def test_column_with_only_numbers_is_read(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    table = word.add_table(2, 2)
    for row, text in zip(table.rows, ["Rent", "Tax"], strict=True):
        set_list(row.cells[0].paragraphs[0]._p, 0, 1)
        row.cells[1].text = text
    document = read(word)
    assert document.text == "1. | Rent\n2. | Tax\n"
    assert document.warnings == ()


def test_unknown_number_alone_in_a_cell_is_marked(word, read):
    table = word.add_table(1, 2)
    set_list(table.cell(0, 0).paragraphs[0]._p, 0, 99)
    table.cell(0, 1).text = "Rent"
    document = read(word)
    assert document.text == f"{UNREADABLE} | Rent\n"
    assert "automatic numbers" in document.warnings[0]


@pytest.mark.parametrize("columns, end", [(1, ""), (2, " | ")])
def test_hidden_part_of_a_merged_cell_is_not_counted(word, read, columns, end):
    add_rules(word, level(0, "decimal", "%1."))
    table = word.add_table(3, columns)
    table.cell(0, 0).merge(table.cell(1, 0))
    for row, text in zip(table._tbl.tr_lst, ["Rent", "", "Tax"], strict=True):
        cell = row.tc_lst[0]
        paragraph = cell.p_lst[0]
        paragraph.add_r().text = text
        set_list(paragraph, 0, 1)
    document = read(word)
    assert document.text == f"1. Rent{end}\n2. Tax{end}\n"
    assert "may differ from Word" in document.warnings[0]


def test_text_boxes_in_different_cells_are_counted_together(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    table = word.add_table(1, 2)
    for cell in table.rows[0].cells:
        cell.text = "Cell"
        box = parse_xml(f"<w:txbxContent {nsdecls('w')}/>")
        cell.paragraphs[0].runs[0]._r.append(box)
        box.append(add_item(word, "Box")._p)
    assert read(word).text == "Cell 1. Box | Cell 2. Box\n"


@pytest.mark.parametrize(
    "field",
    [
        "<w:r><w:instrText> LIST</w:instrText></w:r>"
        "<w:r><w:instrText>NUM </w:instrText></w:r>",
        '<w:fldSimple w:instr=" AUTONUM "/>',
    ],
    ids=["split name", "simple field"],
)
def test_number_from_an_old_field_causes_a_warning(word, read, field):
    paragraph = word.add_paragraph("Text")
    for element in parse_xml(f"<w:p {nsdecls('w')}>{field}</w:p>"):
        paragraph._p.append(element)
    assert "old Word fields" in read(word).warnings[0]


@pytest.mark.parametrize("columns, row", [(1, "Cell"), (2, "Cell | Cell")])
def test_paragraph_joined_to_a_table_is_numbered_like_libreoffice(
    word, read, columns, row
):
    add_rules(word, level(0, "decimal", "%1."))
    add_item(word, "Fees", mark="<w:rPr><w:del/></w:rPr>")
    table = word.add_table(1, columns)
    for cell in table.rows[0].cells:
        cell.text = "Cell"
    set_list(table.cell(0, 0).paragraphs[0]._p, 0, 1)
    add_item(word, "Next")
    document = read(word)
    assert document.text == f"1. Fees\n{row}\n2. Next\n"
    assert "may differ from Word" in str(document.warnings)


@pytest.mark.parametrize("columns, row", [(1, "Cell"), (2, "Cell | Cell")])
def test_deleted_end_inside_a_table_does_not_reach_the_next_paragraph(
    word, read, columns, row
):
    add_rules(word, level(0, "decimal", "%1."))
    table = word.add_table(1, columns)
    for cell in table.rows[0].cells:
        cell.text = "Cell"
        end = parse_xml(f"<w:rPr {nsdecls('w')}><w:del/></w:rPr>")
        cell.paragraphs[0]._p.get_or_add_pPr().append(end)
    add_item(word, "Next")
    assert read(word).text == f"{row}\n1. Next\n"


def test_too_much_text_is_refused(word, read, monkeypatch):
    monkeypatch.setattr(docx_reader, "MAX_TEXT_LENGTH", 1000)
    add_rules(word, level(0, "decimal", "x" * 100 + "%1"))
    table = word.add_table(5, 2)
    for row in table.rows:
        row.cells[0].text = "Text"
        set_list(row.cells[0].paragraphs[0]._p, 0, 1)
    assert read(word).text.count("Text") == 5
    for _ in range(5):
        add_item(word, "Text")
    with pytest.raises(UnreadableFile, match="too much text"):
        read(word)


def test_numbers_alone_in_a_table_with_one_column_are_read(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    for row in word.add_table(2, 1).rows:
        set_list(row.cells[0].paragraphs[0]._p, 0, 1)
    add_item(word, "")
    add_item(word, "Next")
    assert read(word).text == "1.\n2.\n4. Next\n"


@pytest.mark.parametrize("place", ["paragraph", "style", "parent"])
def test_hidden_numbered_paragraph_causes_a_warning(word, read, place):
    add_rules(word, level(0, "decimal", "%1."))
    add_item(word, "First")
    hidden = f"<w:rPr {nsdecls('w')}><w:vanish/></w:rPr>"
    paragraph = add_item(word, "Hidden", mark=hidden if place == "paragraph" else "")
    if place != "paragraph":
        style = word.styles.add_style("Hidden", PARAGRAPH_STYLE)
        style.element.append(parse_xml(hidden))
        if place == "parent":
            parent, style = style, word.styles.add_style("Child", PARAGRAPH_STYLE)
            style.base_style = parent
        paragraph.style = style
    add_item(word, "Last")
    document = read(word)
    assert document.text == "1. First\n2. Hidden\n3. Last\n"
    assert "may differ from Word" in str(document.warnings)


def test_paragraph_can_switch_off_that_its_style_is_hidden(word, read):
    add_rules(word, level(0, "decimal", "%1."))
    style = word.styles.add_style("Hidden", PARAGRAPH_STYLE)
    style.element.append(parse_xml(f"<w:rPr {nsdecls('w')}><w:vanish/></w:rPr>"))
    shown = add_item(word, "Text", mark='<w:rPr><w:vanish w:val="0"/></w:rPr>')
    shown.style = style
    assert read(word).warnings == ()


def test_hidden_text_without_a_number_causes_no_warning(word, read):
    end = parse_xml(f"<w:rPr {nsdecls('w')}><w:vanish/></w:rPr>")
    word.add_paragraph("Hidden")._p.get_or_add_pPr().append(end)
    assert read(word).warnings == ()


def test_restart_that_begins_on_a_deeper_level_causes_a_warning(word, read):
    add_rules(word, level(0, "decimal", "%1."), level(1, "decimal", "%1.%2"))
    restarts = "".join(
        f'<w:lvlOverride w:ilvl="{index}"><w:startOverride w:val="1"/></w:lvlOverride>'
        for index in (0, 1)
    )
    add_list(word, 2, 1, restarts)
    for index, key in ((0, 1), (0, 1), (1, 2), (0, 2)):
        add_item(word, "Text", index, key)
    document = read(word)
    assert document.text == "1. Text\n2. Text\n2.1 Text\n3. Text\n"
    assert "may differ from Word" in document.warnings[0]


@pytest.mark.parametrize("deleted", ["rows", "cells"])
def test_deleted_table_does_not_separate_joined_paragraphs(word, read, deleted):
    add_rules(word, level(0, "decimal", "%1."))
    add_item(word, "Fees", mark="<w:rPr><w:del/></w:rPr>")
    table = word.add_table(2, 2)
    for row in table.rows:
        row.cells[0].text = "Deleted"
        if deleted == "rows":
            mark = parse_xml(f"<w:del {nsdecls('w')}/>")
            row._tr.get_or_add_trPr().append(mark)
            continue
        for cell in row.cells:
            mark = parse_xml(f"<w:cellDel {nsdecls('w')}/>")
            cell._tc.get_or_add_tcPr().append(mark)
    add_item(word, "apply.")
    add_item(word, "Next")
    assert read(word).text == "1. Fees\napply.\n2. Next\n"
