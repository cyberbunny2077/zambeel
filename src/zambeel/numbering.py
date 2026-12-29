"""Work out the list numbers that Word shows, but does not store as text.

A Word file only stores a rule, such as "this paragraph is in list 4, which
starts at 2". The number itself appears when the paragraphs are counted.
"""

import re
from dataclasses import dataclass

from docx.oxml.ns import qn

# Word allows no more than this. Without limits, a small harmful file could
# produce an enormous text.
MAX_LEVELS = 9
MAX_LABEL_LENGTH = 255
MAX_DIGITS = 10
MAX_LETTER_NUMBER = 780
MAX_ROMAN_NUMBER = 3999
# How many list definitions can refer to each other.
MAX_LINKED_LISTS = 10

ROMAN_DIGITS = [
    (1000, "m"),
    (900, "cm"),
    (500, "d"),
    (400, "cd"),
    (100, "c"),
    (90, "xc"),
    (50, "l"),
    (40, "xl"),
    (10, "x"),
    (9, "ix"),
    (5, "v"),
    (4, "iv"),
    (1, "i"),
]


@dataclass(frozen=True)
class Level:
    """How one level of a list looks and counts."""

    kind: str
    pattern: str
    start: str
    restart_limit: str | None
    only_digits: bool
    style_id: str | None
    # The font for basic letters, and the one for all others.
    fonts: tuple


@dataclass(frozen=True)
class Label:
    """What Word shows in front of a paragraph. Without text, it is unknown."""

    text: str | None
    level: Level | None = None


@dataclass(frozen=True)
class Definition:
    levels: dict[int, Level]
    # The rules can be in another list instead, which this style refers to.
    linked_style: str | None


@dataclass(frozen=True)
class NumberedList:
    # Lists with the same definition are counted together.
    definition_id: str
    levels: dict[int, Level]
    # Numbers at which this list starts again.
    restarts: dict[int, str]


class ListRules:
    """The rules for all lists of a document."""

    def __init__(self, roots: list, styles):
        self.styles = styles
        # These are set while counting, so that the user can be warned.
        self.has_unknown = False
        self.has_uncertain = False
        self.elements = {}
        self.definitions = {}
        for root in roots:
            for element in root.findall(qn("w:num")):
                self.elements[element.get(qn("w:numId"))] = element
            for element in root.findall(qn("w:abstractNum")):
                key = element.get(qn("w:abstractNumId"))
                self.definitions[key] = Definition(
                    read_levels(element), get_value(element, "w:numStyleLink")
                )
        # A damaged rule without a number belongs to no paragraph.
        self.elements.pop(None, None)
        self.definitions.pop(None, None)
        self.lists = {}
        self.style_places = {}

    def find_place(self, paragraph, style_id: str | None) -> tuple:
        """Return the list and level of a paragraph, from itself or its style."""
        list_id = get_value(paragraph, "w:pPr", "w:numPr", "w:numId")
        level_text = get_value(paragraph, "w:pPr", "w:numPr", "w:ilvl")
        index = None if level_text is None else to_index(level_text)
        if list_id is None or level_text is None:
            if style_id not in self.style_places:
                self.style_places[style_id] = self.find_style_place(style_id)
            style_list_id, style_index = self.style_places[style_id]
            list_id = style_list_id if list_id is None else list_id
            index = style_index if level_text is None else index
        # List 0 means that the paragraph has no number, whatever its style says.
        return (None if list_id == "0" else list_id), index

    def find_style_place(self, style_id: str | None) -> tuple:
        styles = self.styles.with_parents(style_id)
        list_ids = (get_value(s, "w:pPr", "w:numPr", "w:numId") for s in styles)
        list_id = next((found for found in list_ids if found is not None), None)
        numbered_list = self.find_list(list_id)
        levels = numbered_list.levels if numbered_list else {}
        # A level of a list can name the style that it belongs to.
        linked = {level.style_id: index for index, level in levels.items()}
        for style in styles:
            if style.styleId in linked:
                return list_id, linked[style.styleId]
            level_text = get_value(style, "w:pPr", "w:numPr", "w:ilvl")
            if level_text is not None:
                return list_id, to_index(level_text)
        return list_id, 0

    def find_list(self, list_id: str | None) -> NumberedList | None:
        if list_id not in self.lists:
            self.lists[list_id] = self.load_list(list_id)
        return self.lists[list_id]

    def load_list(self, list_id: str | None) -> NumberedList | None:
        element = self.elements.get(list_id)
        definition_id = self.find_definition(element)
        if definition_id is None:
            return None

        levels = self.definitions[definition_id].levels
        restarts = {}
        for override in element.findall(qn("w:lvlOverride")):
            levels = levels | read_levels(override)
            index = to_index(override.get(qn("w:ilvl"), ""))
            start = get_value(override, "w:startOverride")
            if index is not None and start is not None:
                restarts[index] = start
        return NumberedList(definition_id, levels, restarts)

    def find_definition(self, element) -> str | None:
        """Return the identifier of the definition that a list uses."""
        for _ in range(MAX_LINKED_LISTS):
            definition_id = get_value(element, "w:abstractNumId")
            definition = self.definitions.get(definition_id)
            if definition is None:
                return None
            if definition.linked_style is None:
                return definition_id
            style = self.styles.by_id.get(definition.linked_style)
            list_id = get_value(style, "w:pPr", "w:numPr", "w:numId")
            element = self.elements.get(list_id)
        return None


class ListCounter:
    """Counts the numbered paragraphs of one part of a document, in order."""

    def __init__(self, rules: ListRules):
        self.rules = rules
        self.counts = {}
        # Levels whose number may differ from the one that Word shows.
        self.uncertain = {}
        self.restarted = set()

    def next_label(self, paragraph, style_id: str | None) -> Label | None:
        """Count a paragraph. Return its label, or None if it has none."""
        list_id, index = self.rules.find_place(paragraph, style_id)
        if list_id is None:
            return None
        numbered_list = self.rules.find_list(list_id)
        if numbered_list is None or index not in numbered_list.levels:
            return Label(None)
        try:
            self.count(list_id, numbered_list, index)
            text = self.write_label(numbered_list, index)
        except ValueError:
            return Label(None)
        return Label(text, numbered_list.levels[index])

    def warn_if_numbered(self, paragraph, style_id: str | None) -> None:
        """Warn that Word may count this paragraph differently."""
        list_id, index = self.rules.find_place(paragraph, style_id)
        numbered_list = self.rules.find_list(list_id)
        level = numbered_list.levels.get(index) if numbered_list else None
        if level is not None and level.kind != "bullet":
            self.rules.has_uncertain = True

    def count(self, list_id: str, numbered_list: NumberedList, index: int) -> None:
        counts = self.counts.setdefault(numbered_list.definition_id, {})
        uncertain = self.uncertain.setdefault(numbered_list.definition_id, set())

        if index in numbered_list.restarts and (list_id, index) not in self.restarted:
            counts.pop(index, None)
            uncertain.discard(index)

        for above in range(index):
            # LibreOffice does not restart a level that a list begins below.
            # Word may do this differently.
            is_new = (list_id, above) not in self.restarted
            if above in counts and above in numbered_list.restarts and is_new:
                self.restarted.add((list_id, above))
                uncertain.add(above)

        # If a level above was never used, it counts as used once, like in
        # LibreOffice. Word may do this differently.
        for level_index in range(index + 1):
            if level_index in counts or level_index not in numbered_list.levels:
                continue
            start = numbered_list.levels[level_index].start
            start = numbered_list.restarts.get(level_index, start)
            counts[level_index] = to_number(start)
            self.restarted.add((list_id, level_index))
            if level_index < index:
                uncertain.add(level_index)
            else:
                # The first number is the start itself, so nothing is added.
                counts[level_index] -= 1
        counts[index] += 1

        for deeper in [key for key in counts if key > index]:
            # Deeper levels start again, unless their rule limits this. The rule
            # counts levels from 1, and 0 means that they never start again.
            level = numbered_list.levels.get(deeper)
            limit = level.restart_limit if level else None
            if limit is None or index < to_number(limit):
                del counts[deeper]
                uncertain.discard(deeper)

    def write_label(self, numbered_list: NumberedList, index: int) -> str:
        """Fill the current numbers into a pattern such as "%1.%2"."""
        level = numbered_list.levels[index]
        if len(level.pattern) > MAX_LABEL_LENGTH:
            raise ValueError("the pattern is too long")
        if level.kind == "bullet":
            return level.pattern
        counts = self.counts[numbered_list.definition_id]
        used = {int(digit) - 1 for digit in re.findall("%([1-9])", level.pattern)}
        if not used <= counts.keys() & numbered_list.levels.keys():
            raise ValueError("the pattern uses a level that does not exist")

        def fill_in(match: re.Match) -> str:
            shown = int(match[1]) - 1
            kind = numbered_list.levels[shown].kind
            return write_number(
                counts[shown], "decimal" if level.only_digits else kind
            )

        text = re.sub("%([1-9])", fill_in, level.pattern).strip()
        if len(text) > MAX_LABEL_LENGTH:
            raise ValueError("the label is too long")
        if used & self.uncertain[numbered_list.definition_id]:
            self.rules.has_uncertain = True
        return text


def write_number(number: int, kind: str) -> str:
    if kind == "none":
        return ""
    if kind == "decimal":
        return str(number)
    if kind == "decimalZero":
        return f"{number:02}"
    if kind in ("lowerLetter", "upperLetter"):
        if not 1 <= number <= MAX_LETTER_NUMBER:
            raise ValueError("there is no letter for this number")
        # After "z" come "aa", "bb" and so on.
        repeated, position = divmod(number - 1, 26)
        text = chr(ord("a") + position) * (repeated + 1)
    elif kind in ("lowerRoman", "upperRoman"):
        if not 1 <= number <= MAX_ROMAN_NUMBER:
            raise ValueError("there is no Roman number for this number")
        text = ""
        for value, digits in ROMAN_DIGITS:
            text += digits * (number // value)
            number %= value
    else:
        raise ValueError("the format is not known")
    return text.upper() if kind.startswith("upper") else text


def read_levels(element) -> dict[int, Level]:
    """Read the levels inside a definition. Word allows only nine of them."""
    levels = {}
    for level in element.findall(qn("w:lvl")):
        index = to_index(level.get(qn("w:ilvl"), ""))
        if index is None:
            continue
        # Newer formats are inside a wrapper, so a direct search would miss them.
        kind = next(level.iter(qn("w:numFmt")), None)
        levels[index] = Level(
            kind="decimal" if kind is None else kind.get(qn("w:val"), "unknown"),
            pattern=get_value(level, "w:lvlText") or "",
            start=get_value(level, "w:start") or "0",
            restart_limit=get_value(level, "w:lvlRestart"),
            only_digits=is_on(level.find(qn("w:isLgl"))),
            style_id=get_value(level, "w:pStyle"),
            fonts=(get_font([level], "ascii"), get_font([level], "hAnsi")),
        )
    return levels


def get_font(elements: list, kind: str) -> str | None:
    """Return the first font that is set in these runs, styles or levels."""
    for element in elements:
        fonts = element.find(f"{qn('w:rPr')}/{qn('w:rFonts')}")
        if fonts is not None:
            # A font of the document's theme counts before a named one.
            theme = fonts.get(qn(f"w:{kind}Theme"))
            font = theme or fonts.get(qn(f"w:{kind}"))
            if font:
                return font
    return None


def get_value(element, *path: str) -> str | None:
    """Return the value of a setting inside an element, if there is one."""
    for name in path:
        if element is None:
            return None
        element = element.find(qn(name))
    return None if element is None else element.get(qn("w:val"))


def is_on(setting) -> bool:
    if setting is None:
        return False
    return setting.get(qn("w:val")) not in ("0", "false", "off")


def to_number(text: str) -> int:
    if len(text) > MAX_DIGITS:
        raise ValueError("the number is too long")
    return int(text)


def to_index(text: str) -> int | None:
    """Return the number of a level, or None if there is no such level."""
    try:
        index = to_number(text)
    except ValueError:
        return None
    return index if 0 <= index < MAX_LEVELS else None
