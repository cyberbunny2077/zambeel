"""Find the parts of a Word file that Zambeel cannot read yet, to warn about them."""

from collections.abc import Callable, Iterable, Iterator

from docx.oxml.ns import qn

from zambeel.symbols import DECORATION, translate_symbols

OPEN_XML = "http://schemas.openxmlformats.org/drawingml/2006"
CHARTS = {
    f"{{{OPEN_XML}/chart}}chart",
    # Newer kinds, such as a waterfall chart.
    "{http://schemas.microsoft.com/office/drawing/2014/chartex}chart",
}
DIAGRAM = f"{{{OPEN_XML}/diagram}}relIds"
EMBEDDED_FILE = "{urn:schemas-microsoft-com:office:office}OLEObject"
OLD_SHAPE = "{urn:schemas-microsoft-com:vml}"
# Word draws a watermark as text along a path.
DRAWN_TEXT = f"{OLD_SHAPE}textpath"
# A form field of the kind ActiveX, which can contain a small program.
FORM_FIELD = qn("w:control")
# Handwriting, in the new and the old form.
HANDWRITING = ("}contentPart", "{urn:schemas-microsoft-com:office:office}ink")

DRAWINGS = {qn("wp:inline"), qn("wp:anchor")}
# The name and description of a whole drawing, and of each picture or shape in it.
DRAWING_DETAILS = qn("wp:docPr")
PART_DETAILS = "}cNvPr"

SHAPE = f"{{{OPEN_XML}/main}}"
SHAPE_NUMBER = f"{SHAPE}buAutoNum"
# The settings of a paragraph, and of each list level. A level counts even if no
# paragraph uses it, because that is hard to say, and a warning too many is better.
SHAPE_SETTINGS = {
    f"{SHAPE}{name}"
    for name in ("pPr", "defPPr", *(f"lvl{level}pPr" for level in range(1, 10)))
}


def find_unread_parts(roots: Iterable, is_skipped: Callable) -> list[str]:
    """Return a warning for each kind of content that is not read.

    `is_skipped` says which elements do not count, such as deleted text.
    """
    charts = diagrams = descriptions = files = 0
    has_numbers = has_bullets = has_drawn_text = False
    has_form_fields = has_handwriting = False
    for root in roots:
        for element, is_described in find_visible(root, is_skipped):
            tag = element.tag
            charts += tag in CHARTS
            diagrams += tag == DIAGRAM
            files += tag == EMBEDDED_FILE
            descriptions += has_description(element, is_described)
            has_numbers |= tag == SHAPE_NUMBER
            has_bullets |= tag in SHAPE_SETTINGS and has_special_bullet(element)
            has_form_fields |= tag == FORM_FIELD
            has_handwriting |= tag.endswith(HANDWRITING)
            has_drawn_text |= tag == DRAWN_TEXT and has_text(element, "string")

    warnings = [
        f"contains {count(number, name)} that cannot be read yet"
        for number, name in (
            (charts, "chart"),
            (diagrams, "diagram"),
            (descriptions, "picture description"),
            (files, "embedded file"),
        )
        if number
    ]
    if has_numbers:
        warnings.append("contains automatic numbers in shapes that were not read")
    if has_bullets:
        warnings.append(
            "contains checkboxes or unknown bullets in shapes that were not read"
        )
    if has_drawn_text:
        warnings.append("contains a watermark or drawn text that was not read")
    if has_form_fields:
        warnings.append("contains form fields that were not read")
    if has_handwriting:
        warnings.append("contains handwriting that cannot be read yet")
    return warnings


def find_visible(root, is_skipped: Callable) -> Iterator[tuple]:
    """Return this element and all inside it, without what is skipped.

    The second value says if the element is in a drawing that has a description.
    """
    waiting = [(root, False)]
    while waiting:
        element, is_described = waiting.pop()
        # Comments in the code of a file have no name.
        if not isinstance(element.tag, str) or is_skipped(element):
            continue
        yield element, is_described
        if element.tag in DRAWINGS:
            details = element.find(DRAWING_DETAILS)
            is_described = details is not None and has_text(details, "descr", "title")
        waiting.extend((child, is_described) for child in element)


def has_description(element, is_described: bool) -> bool:
    """Say if this element adds a description of a picture or shape."""
    if element.tag == DRAWING_DETAILS:
        return has_text(element, "descr", "title")
    if element.tag.endswith(PART_DETAILS):
        # Word often repeats the description of the whole drawing here. So a group
        # with a description counts once, even if its pictures have their own.
        return not is_described and has_text(element, "descr", "title")
    return element.tag.startswith(OLD_SHAPE) and has_text(element, "alt")


def has_special_bullet(settings) -> bool:
    """Say if a pasted shape has a bullet that can be more than decoration."""
    font = settings.find(f"{SHAPE}buFont")
    font = None if font is None else font.get("typeface")
    bullets = [
        translate_symbols(bullet.get("char", ""), font).strip()
        for bullet in settings.findall(f"{SHAPE}buChar")
    ]
    return any(bullet and bullet not in DECORATION for bullet in bullets)


def has_text(element, *names: str) -> bool:
    return any(element.get(name, "").strip() for name in names)


def count(number: int, name: str) -> str:
    if number > 1:
        return f"{number} {name}s"
    return f"{'an' if name[0] in 'aeiou' else 'a'} {name}"
