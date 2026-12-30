"""Translate letters of old symbol fonts into the symbols that they show.

In such a font, the letter "þ" can look like a ticked box, for example.
"""

import re

from zambeel.documents import UNREADABLE

WINGDINGS = {
    0x6C: "●",
    0x6E: "■",
    0x6F: "☐",
    0x71: "❑",
    0x76: "❖",
    0x9F: "•",
    0xA7: "▪",
    0xA8: "☐",
    0xD8: "➢",
    0xE0: "→",
    0xFB: "✗",
    0xFC: "✓",
    0xFD: "☒",
    0xFE: "☑",
}
WINGDINGS_2 = {
    0x4F: "✗",
    0x50: "✓",
    0x52: "☑",
    0x53: "☒",
    0x54: "☒",
    0xA3: "☐",
}

GREEK_KEYS = "ABCDEFGHIKLMNOPQRSTUWXYZabcdefghiklmnopqrstuwxyz"
GREEK_LETTERS = "ΑΒΧΔΕΦΓΗΙΚΛΜΝΟΠΘΡΣΤΥΩΞΨΖαβχδεφγηικλμνοπθρστυωξψζ"
SYMBOL = {
    # Digits and these signs look the same as in a normal font.
    **{ord(sign): sign for sign in "0123456789!#%&()+,./:;<=>?[]_{|}"},
    **{ord(k): v for k, v in zip(GREEK_KEYS, GREEK_LETTERS, strict=True)},
    0x2D: "−",
    0xA0: "€",
    0xA3: "≤",
    0xA5: "∞",
    0xAE: "→",
    0xB0: "°",
    0xB1: "±",
    0xB3: "≥",
    0xB4: "×",
    0xB7: "•",
    0xB9: "≠",
    0xD6: "√",
    0xE5: "∑",
}

# Fonts with an empty table are known, but none of their symbols are.
SYMBOL_FONTS = {
    "wingdings": WINGDINGS,
    "wingdings 2": WINGDINGS_2,
    "wingdings 3": {},
    "webdings": {},
    "symbol": SYMBOL,
    "zapfdingbats": {},
}
# Bullets that only decorate the text. All others can say something, such as "x".
# "■" is not one of them, because it can be a filled box in a checklist.
DECORATION = set("•●○◦∙·▪▫◆◇❖►▶▸‣➢➤→»›*o-‐–—−")


# PDF files write some of the font names differently.
PDF_FONT_NAMES = {
    "wingdings2": "wingdings 2",
    "wingdings3": "wingdings 3",
    "symbolmt": "symbol",
}
# These have the same number in the font Symbol and in normal text, or PDFium
# has already translated them.
CERTAIN_SIGNS = "±×÷°µ¬®©•€™"
# PDFium can return these for more than one symbol of Wingdings, because old
# systems gave them different numbers.
UNCERTAIN_LETTERS = "§¨Øàûü"


def translate_symbols(text: str, font: str | None) -> str:
    """Return what the text of a Word file shows in this font.

    Unknown symbols are marked as unreadable.
    """
    table = SYMBOL_FONTS.get((font or "").lower())
    if table is None:
        return text
    # Word can store a space like a symbol, as its number plus 0xF000.
    text = text.replace("\uf020", " ")
    return "".join(translate_character(character, table) for character in text)


def translate_character(character: str, table: dict[int, str]) -> str:
    code = ord(character)
    if 0xF000 <= code <= 0xF0FF:
        # Word often adds 0xF000 to the number of a symbol.
        code -= 0xF000
    if code in table:
        return table[code]
    # Characters above 0xFF are not part of these fonts, so they are normal.
    if character.isspace() or code > 0xFF:
        return character
    return UNREADABLE


def translate_pdf_symbol(character: str, font: str, is_number: bool) -> str:
    """Return what a character of a PDF shows in this font.

    PDFium returns a symbol, a letter or a wrong sign, depending on the file.
    If `is_number` is true, it only knows the number of the character. If the
    meaning is not certain, the character is marked as unreadable.
    """
    name = simplify_font_name(font)
    table = SYMBOL_FONTS.get(PDF_FONT_NAMES.get(name, name))
    if table is None:
        return UNREADABLE if is_number else character
    if is_number:
        return table.get(ord(character), UNREADABLE)

    # PDFium translates the font "Symbol" itself, but not always "SymbolMT".
    if table is SYMBOL:
        if character in CERTAIN_SIGNS and (name == "symbol" or character > "\xff"):
            return character
    elif character in UNCERTAIN_LETTERS:
        return UNREADABLE
    if name == "symbol" and "\x80" <= character <= "\xff":
        return UNREADABLE
    if character > "\xff" and is_western(character):
        # PDFium has taken the symbol for a sign such as a dash.
        return UNREADABLE
    return translate_character(character, table)


def simplify_font_name(font: str) -> str:
    """Turn a name like "ABCDEF+Wingdings-Regular" into "wingdings"."""
    return re.split("[-,]", font.split("+")[-1])[0].lower()


def is_pdf_symbol_font(font: str) -> bool:
    name = simplify_font_name(font)
    return PDF_FONT_NAMES.get(name, name) in SYMBOL_FONTS


def is_western(character: str) -> bool:
    """Say if a character is part of the normal Western European ones."""
    try:
        character.encode("cp1252")
    except UnicodeEncodeError:
        return False
    return True
