"""Tests for checking the quotes of the language model."""

from pathlib import Path

import pytest

from zambeel.chunks import Chunk
from zambeel.citations import START_LENGTH, find_citations, find_similar, simplify
from zambeel.documents import Document, Heading, Page
from zambeel.readers import read_document
from zambeel.storage import Match, Original

FIXTURES = Path(__file__).parent / "fixtures"


def make_match(text, name="rent.pdf", start=0, end=None, pages=(), headings=()):
    document = Document(name, text, tuple(pages), tuple(headings))
    end = len(text) if end is None else end
    chunk = Chunk(
        text[start:end], start, end, document.page_at(start), document.heading_at(start)
    )
    return Match(document, chunk, 0.1, (Original(Path("/a") / name, name, 0.0),))


def cite(text, *passages, number=1):
    (citation,) = find_citations([(number, text)], list(passages))
    return citation


def test_quote_is_shown_as_it_is_in_the_file():
    match = make_match("1. The rent is\n900  euros. It is due.")
    citation = cite("The rent is 900 euros.", match)
    assert citation.text == "The rent is\n900  euros."
    assert citation.match is match


@pytest.mark.parametrize(
    "quote",
    ["The rent is 800 euros.", "The rent is not 900 euros.", "Rent: 900", "9", "€ ."],
)
def test_quote_that_is_not_in_the_text_is_not_real(quote):
    citation = cite(quote, make_match("The rent is 900 euros. € . 9"))
    assert citation.match is citation.page is citation.heading is None
    assert citation.text == quote


@pytest.mark.parametrize(
    "quote, text",
    [
        ("900 euros", "The rent is 1.900 euros"),
        ("900 euros", "The rent is 1900 euros"),
        ("rent is 900", "The rent is 900,50 euros"),
        ("rent is 900", "The rent is 9000 euros"),
        ("valid until May", "The contract is invalid until May"),
        ("The rent is 1.", "The rent is 1.900 euros"),
        ("The rent is 900.", "The rent is 900.50 euros"),
        (".900 euros", "The rent is 1.900 euros"),
        ("900 euros", "Le loyer est de 1 900 euros"),
        ("900 euros", "Le loyer est de 1\u00a0900 euros"),
        ("Le loyer est de 1", "Le loyer est de 1 900 euros"),
        ("900 Franken", "Die Miete beträgt 1'900 Franken"),
        ("Ruhe bis 9", "Ruhe bis 9:30"),
        ("5 °C warm", "Es ist -5 °C warm"),
        ("12 Euro", "Tabelle 1 2 Euro"),
        ("La casa", "La casa\u0306"),
        ("€900", "Balance: -€900"),
        ("900 euros", "Balance: -€900 euros"),
        ("€ 900,00", "Saldo: -€ 900,00"),
        ("900 fällig", "Saldo: -€ 900 fällig"),
        ("CHF 900", "Saldo: -CHF 900"),
        ("900 fällig", "Saldo: -CHF 900 fällig"),
        ("￥900", "余额：－￥900"),
        ("900 euros", "1\u00ad900 euros"),
        ("900 euros", "Balance: \u2010900 euros"),
        ("图书馆开放到9", "图书馆开放到9：30"),
        ("900元", "1，900元"),
        ("refundable deposit", "a non\u2011refundable deposit"),
        ("The tenant can", "The tenant can't keep pets"),
        ("The fee is 1", "The fee is 1/2 of the rent"),
        ("９００元", "１９００元"),
        ("\u200b 900 euros", "1 900 euros"),
    ],
)
def test_part_of_a_number_or_word_is_not_a_quote(quote, text):
    assert cite(quote, make_match(text)).match is None


def test_quote_can_start_after_a_number_and_end_before_a_full_stop():
    assert cite("Pets need consent", make_match("2.Pets need consent.")).match
    assert cite("The rent is 900", make_match("The rent is 900. It is due.")).match


@pytest.mark.parametrize(
    "quote, text",
    [
        ("die Kündigung gilt", "Hier: die Kündi-\ngung gilt."),
        ("die Kündi-\ngung gilt", "Hier: die Kündi-\ngung gilt."),
        ("die Kündigung gilt", "Hier: die Ku\u0308ndigung gilt."),
        ("die Ku\u0308ndigung gilt", "Hier: die Kündigung gilt."),
        ("die Kündigung gilt", "Hier: die Kündi\u00adgung gilt."),
        ("Haus- und Garten", "Hier: Haus-\nund Garten."),
        ("Puteți citi", "Aici: Put\u200beT\u0326i citi.".replace("T", "t")),
        ("借书期限是14天", "借书\n期限是 14 天。"),
        ("1. 900 euros", "Fees: 1. 900 euros"),
        ("900 euros are due", "Fees: 1. 900 euros are due"),
        ("100 members came", "In 2025 100 members came"),
        ("Answer yes|no please.", "Answer yes|no please."),
        ("assurance est valable", "L'assurance est valable"),
        ("It is due", "It is due\n\n  \n"),
        ("The tenant can't keep pets", "The tenant can’t keep pets"),
        ("The tenant can’t keep pets", "The tenant can't keep pets"),
        ('The "service fee" is due', "The “service fee” is due"),
        ('Die "Kaution" ist fällig', "Die „Kaution“ ist fällig"),
    ],
)
def test_other_ways_to_write_the_same_text_are_found(quote, text):
    citation = cite(quote, make_match(text))
    assert citation.match
    # The user sees the text of the file.
    assert citation.text in text


def test_number_that_goes_on_after_the_shown_text_is_not_a_quote():
    text = "x " * 140 + "The rent is 900 euros. The fee is 2 lei."
    cut = text.index("00 euros")
    # The start of a file can end inside a number.
    text = " " * (START_LENGTH - cut) + text
    match = make_match(text, start=text.index("The fee"))
    assert text[:START_LENGTH].endswith("The rent is 9")
    assert cite("The rent is 9", match).match is None
    # So can a passage.
    end = text.index("The fee is 2") + 5
    passage = make_match(text, start=text.index("euros"), end=end)
    assert cite("euros. The f", passage).match is None
    assert cite("euros. The", passage).match


@pytest.mark.parametrize(
    "quote, text, shown",
    [
        ("The rent is 90", "The rent is 90\ufffd euros", "The rent is 90\ufffd"),
        ("The rent is", "The rent is \ufffd euros", "The rent is \ufffd"),
        ("00 euros", "The rent is \ufffd00 euros", "\ufffd00 euros"),
        ("The rent", "The rent is due on \ufffd", "The rent"),
        ("The rent is", "The rent is \ufffd\u0306 euros", "The rent is \ufffd\u0306"),
        ("euros are due", "\ufffd\u0306 euros are due", "\ufffd\u0306 euros are due"),
    ],
)
def test_unreadable_text_next_to_a_quote_is_shown(quote, text, shown):
    assert cite(quote, make_match(text)).text == shown


def test_unreadable_text_on_the_page_before_does_not_change_the_place():
    text = "Signature: \ufffd\nThey need consent."
    start = text.index("They")
    match = make_match(
        text,
        pages=[Page(1, 0), Page(2, start)],
        headings=[Heading("Signature", 0), Heading("Pets", start)],
    )
    citation = cite("They need consent.", match)
    assert (citation.page, citation.heading) == (2, "Pets")


def test_dash_before_a_number_is_shown():
    """It can be a minus or the start of a point in a list."""
    assert cite("900 euros", make_match("Balance: - 900 euros")).text == "- 900 euros"
    assert cite("€900", make_match("Balance: \u2212 €900")).text == "\u2212 €900"
    assert cite("900 due", make_match("Balance: - €900 due")).text == "- €900 due"
    assert cite("900 due", make_match("Balance: - CHF 900 due")).text == "- CHF 900 due"
    assert cite("Pets", make_match("Rules: - Pets")).text == "Pets"


@pytest.mark.parametrize("filler", [" ", "\n", "\u0306", "\u200b", "\ufffd", "-", "<"])
def test_time_grows_evenly_with_the_text(filler):
    """Twenty times the text would take 400 times as long with a slow method."""
    simple, starts, ends = simplify("a" + filler * 1_000_000 + "b")
    assert len(simple) == len(starts) == len(ends)
    assert (starts[0], ends[-1]) == (0, 1_000_002)


def test_quote_from_the_middle_of_a_chinese_sentence_is_found():
    assert cite("借书期限是14天", make_match("图书馆的借书期限是14天。")).match


@pytest.mark.parametrize("quote", ["Puteţi împrumuta cărţi", "Puteți împrumuta cărți"])
@pytest.mark.parametrize("text", ["Puteţi împrumuta cărţi", "Puteți împrumuta cărți"])
def test_both_forms_of_romanian_letters_are_the_same(quote, text):
    citation = cite(quote, make_match(text))
    assert citation.match
    assert citation.text == text


def test_quote_with_a_mark_of_the_prompt_is_found():
    """The model sees another character there, but the user sees the original."""
    match = make_match("Write <file> before the name.")
    assert cite("Write \u2039file> before", match).text == "Write <file> before"


def test_wrong_passage_is_corrected():
    rent = make_match("The rent is 900 euros.", "rent.pdf")
    pets = make_match("Pets need consent.", "pets.pdf")
    for number in (1, 2, 0, -1, 99):
        assert cite("Pets need consent.", rent, pets, number=number).match is pets


def test_same_sentence_comes_from_the_file_that_was_named():
    text = "Rules of a year. The library is closed. Bring your books back."
    old = make_match(text, "2024.pdf", end=16)
    old_end = make_match(text, "2024.pdf", start=17)
    new = make_match(text, "2025.pdf")
    passages = [new, old, old_end]
    assert cite("The library is closed.", *passages, number=1).match is new
    # The passage is wrong, but the file is right.
    assert cite("The library is closed.", *passages, number=2).match is old_end


def test_quote_from_the_start_of_a_file_has_its_own_place():
    text = "Valid in 2025.\nFees\nThe fee is 2 lei."
    match = make_match(
        text,
        start=text.index("The fee"),
        pages=[Page(1, 0), Page(2, 15)],
        headings=[Heading("Valid in 2025.", 0), Heading("Fees", 15)],
    )
    citation = cite("Valid in 2025.", match)
    assert (citation.page, citation.heading) == (1, "Valid in 2025.")


def test_text_that_the_model_was_not_shown_cannot_be_quoted():
    text = "Start. " + "x" * START_LENGTH + " Hidden sentence. The fee is 2 lei."
    match = make_match(text, start=text.index("The fee"))
    assert cite("Hidden sentence.", match).match is None


def test_place_is_that_of_the_quote_and_not_of_its_passage():
    text = "Rent\nIt is 900 euros.\nPets\nThey need consent."
    match = make_match(
        text,
        pages=[Page(1, 0), Page(2, text.index("Pets"))],
        headings=[Heading("Rent", 0), Heading("Pets", text.index("Pets"))],
    )
    assert (match.chunk.page, match.chunk.heading) == (1, "Rent")
    citation = cite("They need consent.", match)
    assert (citation.page, citation.heading) == (2, "Pets")


def test_quote_inside_another_one_is_shown_once():
    match = make_match("2. Pets need consent. Ask first.")
    quotes = [(1, "Pets need consent."), (1, "2. Pets need consent."), (1, " ")]
    quotes += [(1, "Ask first."), (1, "Invented."), (1, "Invented.")]
    citations = find_citations(quotes, [match])
    assert [c.text for c in citations] == [
        "2. Pets need consent.",
        "Ask first.",
        "Invented.",
    ]


def test_only_versions_of_a_cited_file_are_similar():
    matches = []
    for path in sorted([*FIXTURES.glob("*.docx"), *FIXTURES.glob("*.pdf")]):
        document = read_document(path)
        chunk = Chunk(document.text, 0, len(document.text), None, None)
        original = Original(path, path.name, 0.0)
        matches.append(Match(document, chunk, 0.1, (original,)))
    versions = {
        "biblioteca_2024.docx": ["biblioteca_2025.docx"],
        "biblioteca_2025.docx": ["biblioteca_2024.docx"],
    }
    for match in matches:
        title = match.document.text.splitlines()[0]
        citations = find_citations([(1, title)], [match])
        assert citations[0].match is match
        similar = [m.document.filename for m in find_similar(citations, matches * 2)]
        assert similar == versions.get(match.document.filename, [])
    assert find_similar(find_citations([(1, "Invented.")], matches), matches) == []
