"""Check the quotes of the language model against the stored documents."""

import re
import unicodedata
from dataclasses import dataclass

from zambeel.dashes import DASH, find_dashes, include_dashes
from zambeel.documents import UNREADABLE
from zambeel.storage import Match

# How much of the start of a file is shown. It often names a year or a title.
START_LENGTH = 300
# A shorter quote, such as "5", is found almost everywhere and proves nothing.
MIN_CHARACTERS = 3
# Two files that share this part of their words are versions of one document.
# The library rules of 2024 and 2025 share 0.69, and our other files at most 0.29.
SIMILAR = 0.5
# Only this much of each file is compared, so that huge files take no time.
COMPARED_LENGTH = 100_000

# The start of a mark that separates the documents in the prompt.
MARKS = re.compile(r"<(?=\s*/?\s*(documents|file|name|path|start|passage)\b)", re.I)
# Characters that are often written in another way: Romanian letters with a cedilla
# instead of a comma below, and curly instead of straight quotation marks.
SAME_CHARACTERS = str.maketrans("şţŞŢ‘’‚“”„", "șțȘȚ'''" + 3 * '"')
# Chinese has no spaces between words, so a line break there means nothing.
CHINESE = r"[\u2e80-\u9fff\uff00-\uff0f\uff1a-\uffef]"
# A letter or digit of a script that puts spaces between words.
LETTER = rf"(?!{CHINESE})[^\W_]"
WORD = re.compile(rf"{CHINESE}|(?:{LETTER})+")
HYPHENS = "-\N{HYPHEN}\N{NON-BREAKING HYPHEN}\N{SOFT HYPHEN}"
# How much text around a passage is needed to see if a word or number goes on.
MARGIN = 20
# More signs above or below one letter than this have no meaning.
MAX_SIGNS = 10

# What shows that a quote starts or ends inside a word or a number, such as "900"
# in "1.900", "1 900" or "9:00". "\n" stands for the edge of the quote, because
# "simplify" leaves no line breaks in a text. See dashes.py for "-900".
SIGNS = "[.,:'/，．：／]"
CUT = rf"{LETTER}\n{LETTER}|\d\n\d|\d\n{SIGNS}\d|\d{SIGNS}\n\d"
CUT_START = re.compile(
    rf"{CUT}|\d\n{DASH}\d"
    r"|(?<!\d)(?<!\d[.,])\d{1,3}(?: \d{3})* \n\d{3}(?!\d)"
)
CUT_END = re.compile(
    # "can" is not a quote from "can't".
    rf"{CUT}|\d{DASH}\n\d|{LETTER}\n'{LETTER}"
    r"|(?<!\d)(?<!\d[.,])\d{1,3}(?: \d{3})*\n \d{3}(?!\d)"
)
# Something next to a quote that cannot be read is shown with it.
SHOWN_BEFORE = re.compile(rf"{UNREADABLE} ?\n")
SHOWN_AFTER = re.compile(rf"\n ?{UNREADABLE}")


@dataclass(frozen=True)
class Citation:
    """A quote. Everything about its source comes from the storage."""

    # The text as it is in the file, or the model's text if it is in no file.
    text: str
    # The passage with the document and its places. None: the quote is not real.
    match: Match | None = None
    # Where the quote is in the text of the document. The text above can be longer.
    start: int = 0
    end: int = 0
    # The numbers in it that have a minus sign, and if another dash can be one.
    negative: tuple[str, ...] = ()
    unclear_dash: bool = False

    @property
    def page(self) -> int | None:
        return self.match.document.page_at(self.start) if self.match else None

    @property
    def heading(self) -> str | None:
        return self.match.document.heading_at(self.start) if self.match else None


def find_citations(
    quotes: list[tuple[int, str]], passages: list[Match]
) -> tuple[Citation, ...]:
    """Look up every quote, given with the number of the passage it names.

    A quote inside another one is left out, because it adds nothing.
    """
    found: list[Citation] = []
    for number, text in quotes:
        if not text.strip():
            continue
        new = find_citation(number, text, passages)
        if not any(contains(old, new) for old in found):
            found = [old for old in found if not contains(new, old)] + [new]
    return tuple(found)


def find_citation(number: int, text: str, passages: list[Match]) -> Citation:
    """Find a quote in the text that the model was shown.

    The passage that the model names comes first, then the rest of its file, and
    then the other files, because the model sometimes names the wrong passage.
    """
    unknown = Citation(" ".join(text.split()))
    if sum(character.isalnum() for character in text) < MIN_CHARACTERS:
        return unknown
    named = passages[number - 1] if 0 < number <= len(passages) else None
    places = [(match, match.chunk.start, match.chunk.end) for match in passages]
    places += [(match, 0, START_LENGTH) for match in passages]
    if named:
        file = named.originals[0].fingerprint
        # Sorting keeps the order of places that are equal here.
        places.sort(key=lambda place: place[0].originals[0].fingerprint != file)
        places.insert(0, (named, named.chunk.start, named.chunk.end))
    for match, start, end in places:
        whole = match.document.text
        if found := find_quote(text, whole, start, end):
            first, last, left, right = found
            dashes = [
                dash
                for dash in find_dashes(whole, left, right)
                if left <= dash.start and dash.end <= right
            ]
            return Citation(
                whole[left:right],
                match,
                first,
                last,
                tuple(dash.number for dash in dashes if dash.kind == "minus"),
                any(dash.kind == "unclear" for dash in dashes),
            )
    return unknown


def find_quote(
    quote: str, text: str, shown_start: int, shown_end: int
) -> tuple[int, int, int, int] | None:
    """Find a quote in the part of a text that the model was shown.

    Return where the quote starts and ends, and then where the text to show does.
    """
    offset = max(0, shown_start - MARGIN)
    simple, starts, ends = simplify(text[offset : shown_end + MARGIN])
    wanted = simplify(quote)[0].strip()
    first = simple.find(wanted)
    while first != -1:
        last = first + len(wanted)
        start, end = starts[first], ends[last - 1]
        before = f"{simple[max(0, first - MARGIN) : first]}\n{wanted[:MARGIN]}"
        after = f"{wanted[-MARGIN:]}\n{simple[last : last + MARGIN]}"
        if (
            start is not None
            and end is not None
            and shown_start <= offset + start
            and offset + end <= shown_end
            and not CUT_START.search(before)
            and not CUT_END.search(after)
            and (dashes := include_dashes(text, offset + start, offset + end))
        ):
            left, right = dashes
            if hit := SHOWN_BEFORE.search(before):
                # The sign is the first character of the hit.
                sign = starts[first - (before.index("\n") - hit.start())]
                left = min(left, offset + sign)
            if hit := SHOWN_AFTER.search(after):
                right = max(right, offset + ends[last + len(hit.group()) - 2])
            return offset + start, offset + end, left, right
        first = simple.find(wanted, first + 1)
    return None


def simplify(text: str) -> tuple[str, list[int | None], list[int | None]]:
    """Return a text without differences in writing that change no meaning.

    These are spaces, line breaks, words split at the end of a line, invisible
    characters, and letters with a sign above or below that can be stored in
    several ways. Also return where every character starts and ends in the
    original. None: the middle of a letter that needs several characters.
    """
    letters: list[tuple[str, int, int]] = []
    for position, character in enumerate(clean(text)):
        category = unicodedata.category(character)
        if category == "Cf" and character not in HYPHENS:
            continue
        earlier, start, _ = letters[-1] if letters else ("", position, position)
        if character.isspace() and earlier.isspace():
            letters[-1] = (earlier, start, position + 1)
        elif category.startswith("M") and earlier:
            # A mark for unreadable text stays the same with any sign.
            if earlier != UNREADABLE and len(earlier) <= MAX_SIGNS:
                earlier += character
            letters[-1] = (earlier, start, position + 1)
        else:
            letters.append((character, position, position + 1))

    simple: list[str] = []
    starts: list[int | None] = []
    ends: list[int | None] = []
    for index, (letter, start, end) in enumerate(letters):
        before = simple[-1] if simple else ""
        after = "".join(other for other, _, _ in letters[index + 1 : index + 3])
        if letter in HYPHENS and before.isalpha() and after.lstrip()[:1].isalpha():
            continue
        if letter.isspace():
            split_word = index and letters[index - 1][0] in HYPHENS and before.isalpha()
            if split_word or re.match(CHINESE, before) or re.match(CHINESE, after):
                continue
            letter = " "
        letter = unicodedata.normalize("NFC", letter).translate(SAME_CHARACTERS)
        simple += letter
        more = [None] * (len(letter) - 1)
        starts += [start, *more]
        ends += [*more, end]
    return "".join(simple), starts, ends


def clean(text: object) -> str:
    """Return a text in which nothing looks like one of the marks in the prompt."""
    # Paths can contain characters that are not valid text.
    valid = str(text).encode(errors="replace").decode()
    return MARKS.sub("\N{SINGLE LEFT-POINTING ANGLE QUOTATION MARK}", valid)


def contains(outer: Citation, inner: Citation) -> bool:
    if outer.match is None or inner.match is None:
        return outer.match is inner.match and outer.text == inner.text
    return (
        outer.match.originals[0].fingerprint == inner.match.originals[0].fingerprint
        and outer.start <= inner.start
        and inner.end <= outer.end
    )


def find_similar(citations: tuple[Citation, ...], matches: list[Match]) -> list[Match]:
    """Return one match of every file that is much like a cited one."""
    cited = {
        citation.match.originals[0].fingerprint: find_words(citation.match)
        for citation in citations
        if citation.match
    }
    others: dict[str, Match] = {}
    for match in matches:
        if match.originals[0].fingerprint not in cited:
            others.setdefault(match.originals[0].fingerprint, match)

    similar = []
    for match in others.values():
        words = find_words(match)
        shares = [len(words & own) / len(words | own) for own in cited.values()]
        if max(shares, default=0) >= SIMILAR:
            similar.append(match)
    return similar


def find_words(match: Match) -> set[str]:
    text = match.document.text[:COMPARED_LENGTH].translate(SAME_CHARACTERS)
    return set(WORD.findall(text.casefold()))
