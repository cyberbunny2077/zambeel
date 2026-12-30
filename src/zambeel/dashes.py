"""Tell a minus sign from other dashes next to a number, by looking around it.

First find out what every number is: a date, a time, money, a percentage or a plain
number. Then decide what a dash between or before them can mean. For example, no
amount can be subtracted from a date, so "01.05.2026 -500,00 €" contains a minus.

The language model decides from the whole context what a dash means. This code makes
sure that a quote never hides it: in a text about banking, every dash next to a number
is shown, except those that clearly mean something else.
"""

import re
import unicodedata
from bisect import bisect_left, bisect_right
from dataclasses import dataclass

# How much text around a quote is read, so that its line and the next are known.
MARGIN = 300
# The start of a document often says what it is, such as a bank statement.
TITLE_LENGTH = 1_000

DASHES = (
    r"\-\N{HYPHEN}\N{NON-BREAKING HYPHEN}\N{SOFT HYPHEN}\N{EN DASH}\N{MINUS SIGN}"
    r"\N{FULLWIDTH HYPHEN-MINUS}"
)
DASH = f"[{DASHES}]"
# A letter or digit, but not a Chinese one, because Chinese has no spaces.
CHARACTER = r"(?![\u2e80-\u9fff])\w"
CURRENCY_CODE = (
    "(?:EUR|USD|CHF|GBP|RON|CNY|RMB|JPY|AUD|CAD|SEK|NOK|DKK|PLN|CZK|HUF|TRY|INR)"
)
MONEY = rf"(?:(?:[A-Z]{{1,2}})?[€$£¥￥＄]|{CURRENCY_CODE}|Fr\.|kr\.?)"
MONEY_AFTER = rf"(?:{MONEY}|(?:[Ee]uros?|[Dd]ollars?|[Ll]ei|[Ll]eu)\b|元)"
# Such as "900", "1.900,00" or "1 900".
NUMBER = (
    r"(?:\d{1,3}(?:[ \u00a0]\d{3})+(?!\d)(?:[.,]\d+)?|\d(?:[\d.,'’]*\d)?)"
)
DECIMALS = (
    r"(?:\d{1,3}(?:[ \u00a0]\d{3})+|\d{1,3}(?:[.,'’]\d{3})+|\d+)[.,]\d\d(?![.,]?\d)"
)
SPACES = r"[^\S\n]{0,3}"
DAY, MONTH = r"(?:0?[1-9]|[12]\d|3[01])", r"(?:0?[1-9]|1[0-2])"
YEAR = r"(?:19|20)\d\d"
MONTH_NAME = (
    r"(?i:jan(?:uary|uar|vier)?|jänner|ianuarie|ian|enero|ene"
    r"|feb(?:ruary|ruar|ruarie|rero)?|février|févr?"
    r"|mar(?:ch|s|zo|tie)?|märz|mrz|apr(?:il|ilie)?|avril|avr|abril|abr|may|mayo|mai"
    r"|june?|juni|juin|junio|iunie|iun|july?|juli|juillet|juil|julio|iulie|iul"
    r"|aug(?:ust)?|août|agosto|ago|sept?(?:ember|embre|embrie)?|septiembre"
    r"|oct(?:ober|obre|ubre|ombrie)?|okt(?:ober)?"
    r"|nov(?:ember|embre|iembre)?|noi(?:embrie)?"
    r"|dec(?:ember|embrie)?|dez(?:ember)?|déc(?:embre)?|dic(?:iembre)?)\b\.?"
)
VALUE = re.compile(
    rf"(?<!{CHARACTER})(?:"
    r"(?P<date>"
    rf"{YEAR}(?:{DASH}{MONTH}{DASH}|/{MONTH}/|\.{MONTH}\.){DAY}(?!\d)"
    rf"|{DAY}(?:{DASH}{DAY}{DASH}|/{DAY}/|\.{MONTH}\.)(?:\d{{4}}|\d\d)(?!\d)"
    rf"|{DAY}\.{MONTH}\.(?!\d)|{MONTH}/{YEAR}(?!\d)"
    rf"|\d{{4}}年{MONTH}月(?:{DAY}日)?"
    rf"|{DAY}(?:\.|er|st|nd|rd|th)?\ (?:de\ )?{MONTH_NAME}(?:\ (?:de\ )?{YEAR})?"
    rf"|{MONTH_NAME}\ {YEAR}(?!\d)"
    rf"|{MONTH_NAME}\ {DAY}(?:st|nd|rd|th)?(?:,?\ {YEAR})?(?![\d.,:])"
    r")"
    r"|(?P<time>\d\d?[:：]\d\d(?:[:：]\d\d)?(?!\d))"
    rf"|(?P<percent>{NUMBER}\s?[%°])"
    rf"|(?P<money>{MONEY}{SPACES}{NUMBER}|{NUMBER}{SPACES}{MONEY_AFTER}|{DECIMALS})"
    rf"|(?P<number>{NUMBER}))"
)
# "900 days" is no amount of money.
UNIT = re.compile(
    r"\s?(?i:seconds?|minutes?|hours?|days?|weeks?|months?|years?|times"
    r"|sekunden?|minuten?|stunden?|uhr|tage?n?|wochen?|monate?n?|jahre?n?|mal"
    r"|segundos?|minutos?|horas?|días?|semanas?|mes(?:es)?|años?"
    r"|secondes?|heures?|jours?|semaines?|mois|ans|années?"
    r"|ore|oră|zile?|săptămân[iă]|lun[iă]|ani"
    r"|秒|分钟|小时|点|天|日|周|个月|月|年)(?![^\W\d_\u2e80-\u9fff])"
)
# The catch-all for texts about banking: a number close to a dash, on either side.
# Between them can be spaces, one sign, or an unknown currency such as "SGD".
NUMBER_BEFORE = re.compile(
    rf"(?<!\d)(?<!\d[.,])(?P<number>{NUMBER})"
    rf"(?P<between>[^\S\n]{{0,10}}(?:{MONEY_AFTER}|[^\w\s])?"
    r"[^\S\n]{0,10})\Z"
)
NUMBER_AFTER = re.compile(
    rf"\s{{0,10}}(?:[^\W\d_]{{1,5}}\.?|[^\w\s])?\s{{0,10}}(?P<number>{NUMBER})"
)
# "HF-0000-0827". A currency or a word such as "Saldo" does not start a code.
CODE = re.compile(
    rf"(?<!{CHARACTER})(?!{MONEY}{DASH})(?!\d)"
    rf"(?P<word>(?:{CHARACTER})+)(?:{DASH}(?:{CHARACTER})+)*?"
    rf"{DASH}\d(?:{CHARACTER})*(?:{DASH}(?:{CHARACTER})+)*"
)
# "Balance (EUR)" and "Balance" are the same here.
MONEY_AT_END = re.compile(rf"[\s(]*{MONEY}[\s)]*$")

# After these, "- 900" is probably a minus and not a dash between two words.
AMOUNT_WORDS = (
    *("balance", "total", "amount", "sum", "difference"),
    *("saldo", "summe", "betrag", "gesamt", "guthaben", "kontostand", "differenz"),
    *("solde", "montant", "importe", "diferencia", "sold", "sumă", "suma"),
    *("余额", "总额", "金额", "合计"),
)
# In a text about these, no dash before an amount is left out.
BANKING = re.compile(
    r"bank|banc|banq|balance|\baccount|statement|\bloan|credit|debit|overdraft"
    r"|mortgage|konto|saldo|kredit|darlehen|lastschrift|überweisung|hypothek"
    r"|\bcuenta|extracto|crédit|débit|préstamo|hipotec|\bcompte|\bsolde|\bprêt"
    r"|relevé|hypothèque|extras de cont|\bcont(?:ul|ului)?\b|\bsold(?:ul)?\b"
    r"|contract de împrumut|ipotec"
    r"|银行|账户|余额|贷款|借款|对账单|信用",
    re.I,
)
NEGATIVE_WORD = re.compile(r"(?:minus|menos|moins|negativ\w*|négati\w*|负)\W*$", re.I)


@dataclass(frozen=True)
class Value:
    # "date", "time", "percent", "money" or "number".
    kind: str
    text: str
    start: int
    end: int

    @property
    def number(self) -> str:
        hit = re.search(NUMBER, self.text)
        return hit.group() if hit else ""

    @property
    def is_day(self) -> bool:
        """Say if it can be the day in "1-3 May"."""
        return self.kind == "number" and re.fullmatch(r"\d\d?", self.text) is not None


@dataclass(frozen=True)
class Dash:
    # "minus", "unclear" (can be a minus), "range", "code", "point" (of a list)
    # or "dash" (between words).
    kind: str
    # The dash with its number, or the whole range or code.
    start: int
    end: int
    number: str = ""


def find_dashes(text: str, start: int, end: int) -> list[Dash]:
    """Return every dash next to a number in or around a part of a text."""
    first = max(0, start - MARGIN)
    # Invisible characters could hide that a dash belongs to a number.
    kept = [
        (character, position)
        for position, character in enumerate(text[first : end + MARGIN], first)
        if unicodedata.category(character) != "Cf" or character == "\N{SOFT HYPHEN}"
    ]
    visible = "".join(character for character, _ in kept)
    banking = bool(BANKING.search(text[:TITLE_LENGTH]) or BANKING.search(visible))
    return [
        Dash(
            dash.kind,
            kept[dash.start][1],
            kept[dash.end - 1][1] + 1,
            dash.number,
        )
        for dash in read_dashes(visible, banking)
    ]


def read_dashes(text: str, banking: bool) -> list[Dash]:
    values = find_values(text)
    money = [value for value in values if value.kind == "money"]
    dashes = [
        Dash("code", hit.start(), hit.end())
        for hit in CODE.finditer(text)
        if not is_word_with_amount(hit, money, banking)
    ]
    inside = {i for code in dashes for i in range(code.start, code.end)}
    values = [value for value in values if value.start not in inside]
    for value in values:
        if value.kind == "date" and re.search(DASH, value.text):
            # "2027-03-01" is one date, and a part of it is another one.
            dashes.append(Dash("range", value.start, value.end))
            inside.update(range(value.start, value.end))
    starts, ends = [v.start for v in values], [v.end for v in values]
    for hit in re.finditer(DASH, text):
        position = hit.start()
        if position in inside:
            continue
        after = bisect_left(starts, position)
        before = bisect_right(ends, position) - 1
        right = values[after] if after < len(values) else None
        left = values[before] if before >= 0 else None
        if right and not re.fullmatch(r"\s{0,10}", text[position + 1 : right.start]):
            right = None
        if left and not re.fullmatch(r"\.?[^\S\n]{0,10}", text[left.end : position]):
            left = None
        dash = read_dash(text, position, left, right, banking)
        if dash:
            dashes.append(dash)
        # In "500-EUR 05/03", the dash touches the number before it.
        doubtful = dash is None or dash.kind in ("dash", "point", "unclear")
        if dash and dash.kind == "minus" and dash.start == position:
            doubtful = text[position - 1 : position].isdigit()
        if banking and doubtful:
            dashes += find_possible_minus(text, position, values)
    return dashes


def find_possible_minus(text: str, position: int, values: list[Value]) -> list[Dash]:
    """Link a dash that no other rule could explain to the numbers on both sides.

    An unknown format then gets a note too many, and no minus is lost silently.
    """
    found = []
    # A date, a time or a percentage is no amount, and neither is "3 months".
    others = [value for value in values if value.kind not in ("money", "number")]

    def is_other(start: int, end: int) -> bool:
        return bool(UNIT.match(text, end)) or any(
            value.start < end and start < value.end for value in others
        )

    if hit := NUMBER_AFTER.match(text, position + 1):
        if not is_other(*hit.span("number")):
            found.append(Dash("unclear", position, hit.end(), hit["number"]))
    offset = max(0, position - 60)
    if hit := NUMBER_BEFORE.search(text[offset:position]):
        start, end = (offset + place for place in hit.span("number"))
        # "24-monatlich" is a word.
        in_word = not hit["between"] and re.match(
            rf"(?!{MONEY_AFTER}|{MONEY})[^\W\d_]", text[position + 1 :][:10]
        )
        if not is_other(start, end) and not in_word:
            found.append(Dash("unclear", start, position + 1, hit["number"]))
    return found


def is_word_with_amount(hit: re.Match, money: list[Value], banking: bool) -> bool:
    """Say if this is no code, but "Miete-500,00 €"."""
    if hit["word"].casefold().endswith(AMOUNT_WORDS):
        return True
    if any(hit.start() < value.start < hit.end() <= value.end for value in money):
        return True
    # In a text about banking, only capital letters make a code: "KB-4711".
    return banking and not hit["word"].isupper() and len(hit["word"]) > 2


def find_values(text: str) -> list[Value]:
    return [
        Value(hit.lastgroup, hit.group(), hit.start(), hit.end())
        for hit in VALUE.finditer(text)
    ]


def read_dash(
    text: str, position: int, left: Value | None, right: Value | None, banking: bool
) -> Dash | None:
    """Decide what one dash means. The values are those directly next to it."""
    following = text[position + 1 : position + 2]
    if left and not re.match(r"\w", following):
        if after := read_dash_after(text, position, left, right, banking):
            return after
    if right is None:
        return None

    space_before = text[position - 1 : position].isspace()
    space_after = right.start > position + 1
    sign = (position, right.end, right.number)
    # In a text about banking, everything that can be a minus is shown as one.
    careful = banking and right.kind in ("money", "number")
    careful = careful and not (right.kind == "number" and UNIT.match(text, right.end))
    if left is None:
        if not space_after:
            in_word = re.match(r"[^\W\d_]", text[position - 1 : position])
            certain = right.kind == "money" or not in_word
            return Dash("minus" if certain else "unclear", *sign)
        return Dash("unclear" if careful else read_context(text, position), *sign)

    if space_before and not space_after:
        # "Rent -900" and "01.05. -900", but also a badly written "10 -12".
        return Dash("minus" if right.kind == "money" else "unclear", *sign)
    if can_be_range(left, right):
        if careful and (left.kind == right.kind or left.kind == "money"):
            return Dash("unclear", left.start, right.end, right.number)
        # "1 May-3" is a period, but "01.05.2026 - 50" can be a payment.
        if not careful or (left.kind == "date" and not space_after):
            return Dash("range", left.start, right.end)
    if right.kind == "money":
        return Dash("unclear" if space_after else "minus", *sign)
    return Dash("unclear" if careful or not space_after else "dash", *sign)


def read_dash_after(
    text: str, position: int, left: Value, right: Value | None, banking: bool
) -> Dash | None:
    """Decide if a dash is a minus that stands after its number: "900,00-"."""
    touches = left.end == position
    sign = (left.start, position + 1, left.number)
    # The next line is about something else.
    if right and "\n" in text[position:right.start] and banking:
        right = None
    if left.kind == "money":
        if touches and (right is None or not can_be_range(left, right)):
            return Dash("minus", *sign)
        if banking and (right is None or right.kind not in ("money", "number")):
            return Dash("unclear", *sign)
    if left.kind == "number" and banking and touches and right is None:
        return Dash("unclear", *sign)
    return None


def can_be_range(left: Value, right: Value) -> bool:
    """Say if two values can be the start and the end of the same range."""
    kinds = {left.kind, right.kind}
    if len(kinds) == 1:
        return True
    if "date" in kinds:
        return left.is_day or right.is_day
    if "time" in kinds:
        # "9-17:00"
        whole = left if left.kind == "number" else right
        return whole.is_day and int(whole.text) <= 24
    return "number" in kinds


def read_context(text: str, position: int) -> str:
    """Decide what a dash means that is not next to a value on its left."""
    before, after = text[:position].split("\n"), text[position:].split("\n")
    in_line = before[-1].strip()
    if not in_line:
        lines = [*before[-2:-1], before[-1] + after[0], *after[1:2]]
        points = [line for line in lines if re.match(rf"\s*{DASH}\s", line)]
        # Amounts below each other can be a list, or payments from an account.
        only_amounts = all(starts_with_amount_only(line) for line in points)
        return "unclear" if len(points) == 1 or only_amounts else "point"
    in_line = MONEY_AT_END.sub("", in_line)
    if not in_line or in_line[-1] in ":：|=(" or in_line[-1].isdigit():
        return "unclear"
    return "unclear" if in_line.casefold().endswith(AMOUNT_WORDS) else "dash"


def starts_with_amount_only(line: str) -> bool:
    """Say if a line, or its first table cell, is only a dash and an amount."""
    cell = re.sub(rf"^\s*{DASH}", "", line.split("|")[0]).strip(" \t\u00a0.;,")
    values = find_values(cell)
    return len(values) == 1 and values[0].text == cell


def include_dashes(text: str, start: int, end: int) -> tuple[int, int] | None:
    """Extend a quote, so that it does not hide a minus or a part of a range.

    Return None if the quote is only a part of a code, such as a contract number.
    """
    dashes = find_dashes(text, start, end)

    def cuts(dash: Dash, left: int, right: int) -> bool:
        return dash.start < left < dash.end or dash.start < right < dash.end

    if any(dash.kind == "code" and cuts(dash, start, end) for dash in dashes):
        return None
    shown = [dash for dash in dashes if dash.kind in ("minus", "unclear", "range")]
    left, right = start, end
    while more := [dash for dash in shown if cuts(dash, left, right)]:
        left = min(left, *(dash.start for dash in more))
        right = max(right, *(dash.end for dash in more))
        # Only a range can contain another dash, such as the minus in "-5 - 10".
        if all(dash.kind != "range" for dash in more):
            break
    return left, right


def find_lost_minus(answer: str, numbers: list[str]) -> list[str]:
    """Return the negative numbers of the quotes that are positive in the answer."""
    negative = {
        simplify_number(dash.number)
        for dash in find_dashes(answer, 0, len(answer))
        if dash.kind in ("minus", "unclear")
    }
    named = set()
    for value in find_values(answer):
        if NEGATIVE_WORD.search(answer[max(0, value.start - 20) : value.start]):
            negative.add(simplify_number(value.number))
        named.add(simplify_number(value.number))
    lost = [n for n in numbers if simplify_number(n) in named - negative]
    return list(dict.fromkeys(lost))


def simplify_number(number: str) -> str:
    """Return the same text for "1.900,00", "1,900.00" and "1 900"."""
    return re.sub(r"\D", "", re.sub(r"[.,]00$", "", number))
