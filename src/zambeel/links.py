"""Find the addresses behind the links of a Word file.

Word stores a link in two ways: as an element that names an entry in a list of
addresses, or as a field, which is a small command such as HYPERLINK "https://...".
"""

import re

from docx.oxml.ns import qn

LINK_ID = qn("r:id")
WORDS = re.compile(r'\\[a-z]\b|"[^"]*"|\S+', re.I)
# These options of the command are followed by a value.
OPTIONS_WITH_VALUE = ("\\l", "\\o", "\\t")
# The start of an address that only says what to do with it.
KINDS = re.compile(r"^(?:mailto|tel):", re.I)
START = re.compile(r"^(?:https?://)?(?:www\.)?")
# What can stand directly next to an address in a sentence.
MARKS = ".,;:!?()[]<>\"'"


def load_addresses(part) -> dict[str, str]:
    """Return the addresses of all links to the outside in this part of the file."""
    return {
        relation_id: " ".join(relation.target_ref.split())
        for relation_id, relation in part.rels.items()
        if relation.is_external and relation.reltype.endswith("/hyperlink")
    }


def read_command(command: str) -> str:
    """Return the address in the command of a field, or an empty text."""
    words = WORDS.findall(command)
    if not words or words[0].upper() != "HYPERLINK":
        return ""
    address = place = ""
    option = None
    for word in words[1:]:
        value = word.strip('"')
        if option:
            place = value if option == "\\l" else place
            option = None
        elif word.lower() in OPTIONS_WITH_VALUE:
            option = word.lower()
        elif not address and not re.fullmatch(r"\\[a-z]", word, re.I):
            # A field stores each backslash twice.
            address = value.replace("\\\\", "\\")
    return add_place(address, place)


def add_place(address: str, place: str | None) -> str:
    """Add the place inside the page. Without an address, it is in the same file."""
    return f"{address}#{place}" if address and place else address


def show_address(address: str, shown: str) -> str:
    """Return the address in brackets, or nothing if the text already shows it.

    The text must show exactly this address, because a similar one can be a fraud.
    """
    address = KINDS.sub("", " ".join(address.split()))
    # An address such as "#costs" is a place in the same file.
    if not address or address.startswith("#"):
        return ""
    # What people do not write does not count, such as "https://".
    wanted = START.sub("", address.casefold()).rstrip("/" + MARKS)
    shown = " ".join(shown.casefold().split())
    # The first check is fast, so that a harmful file cannot take a lot of time.
    if wanted in shown and re.search(
        rf"(?:^|[ {re.escape(MARKS)}])(?:https?://)?(?:www\.)?{re.escape(wanted)}"
        rf"/?[{re.escape(MARKS)}]*(?: |$)",
        shown,
    ):
        return ""
    return f" ({address})"
