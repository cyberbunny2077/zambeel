"""Command-line interface for Zambeel."""

import argparse
import sqlite3
import sys
import unicodedata
from collections.abc import Iterable
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

from zambeel.answers import (
    SEARCH_LIMIT,
    OllamaLanguageModel,
    answer_question,
    choose_passages,
)
from zambeel.citations import Citation, find_similar
from zambeel.config import config_path, database_path, load_config
from zambeel.dashes import find_lost_minus
from zambeel.documents import UNREADABLE
from zambeel.embeddings import OllamaEmbedder
from zambeel.importer import import_file
from zambeel.storage import Match, SqliteStorage, format_date


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="zambeel",
        description="A personal portable knowledge wallet.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('zambeel')}",
    )
    commands = parser.add_subparsers(title="commands", dest="command")
    importing = commands.add_parser("import", help="read a file and store it")
    importing.add_argument("file", type=Path, help="a PDF or DOCX file")
    searching = commands.add_parser("search", help="find passages about a question")
    asking = commands.add_parser("ask", help="answer a question from the files")
    for command in (searching, asking):
        command.add_argument("question", help="the question, in quotation marks")

    arguments = parser.parse_args()
    if arguments.command is None:
        parser.print_help()
        return
    try:
        if arguments.command == "import":
            run_import(arguments.file)
        elif arguments.command == "search":
            run_search(arguments.question)
        else:
            run_ask(arguments.question)
    except KeyboardInterrupt:
        fail("stopped")
    except FileNotFoundError as error:
        fail(f"{error.filename}: file not found")
    except sqlite3.Error as error:
        fail(f"the database cannot be used: {error}")
    except (OSError, RuntimeError, ValueError) as error:
        fail(str(error))


def run_import(path: Path) -> None:
    config = load_config(config_path())
    show(f"Importing {path.name} ...")
    result = import_file(
        path, lambda: OllamaEmbedder(config.embedding_model), database_path()
    )

    name = result.document.filename
    count = f"{result.chunk_count} passage{'s' if result.chunk_count > 1 else ''}"
    earlier = result.earlier_places
    added = [path for path in result.paths if path not in earlier]
    kept = [path for path in earlier if path not in result.paths]
    if not earlier:
        show(f"Stored {name} ({count}).")
    elif not added:
        show(f"Read {name} again and replaced its stored text ({count}).")
    else:
        show(f"The content of {name} was already stored ({count}).")
        show("Its text was replaced, and this place was added.")
    if len(result.paths) > 1:
        real, link = result.paths
        show(f"{link} is a link to {real}. Both places are stored.")
    if kept:
        show("The same content is also stored for these places, which are kept:")
    for path in kept:
        show(f"- {path}")
    if result.namesakes:
        show("Also stored, with the same name but other content (nothing changed):")
    for namesake in result.namesakes:
        note = ""
        if namesake.path in result.paths:
            note = " (other content was found at this path before)"
        date = format_date(namesake.modified)
        show(f"- {namesake.path}{note}, last changed {date}")
    for warning in result.document.warnings:
        show(f"Warning: {name} {warning}")


def find_matches(question: str, limit: int) -> list[Match]:
    if not question.strip():
        raise ValueError("the question is empty")
    nothing_stored = "no documents are stored yet, add one with: zambeel import <file>"
    database = database_path()
    if not database.exists():
        raise ValueError(nothing_stored)
    embedder = OllamaEmbedder(load_config(config_path()).embedding_model)
    with closing(SqliteStorage(database, embedder.model)) as storage:
        matches = storage.find_closest(embedder.embed([question])[0], limit)
    if not matches:
        raise ValueError(nothing_stored)
    return matches


def run_search(question: str) -> None:
    matches = find_matches(question, limit=5)
    # The files in the order of their best passage. The same content is stored
    # only once, so its fingerprint stands for the file.
    files: dict[str, list[tuple[int, Match]]] = {}
    for rank, match in enumerate(matches, start=1):
        files.setdefault(match.originals[0].fingerprint, []).append((rank, match))
    for number, ranked in enumerate(files.values()):
        if number == 0:
            show("Most likely file:")
        elif number == 1:
            show("Other files you may have meant:")
        show("")
        show_file(ranked)


def run_ask(question: str) -> None:
    matches = find_matches(question, SEARCH_LIMIT)
    passages = choose_passages(question, matches)
    model = OllamaLanguageModel(load_config(config_path()).language_model)
    show("Looking for the answer. The first one can take some minutes.", sys.stderr)
    answer = answer_question(question, passages, model)

    show(answer.text)
    if answer.status == "unsupported":
        return
    if answer.guess:
        show("")
        show("This is only a guess, please check it:")
        show(answer.guess)
    if any(citation.match is None for citation in answer.citations):
        show("Part of this answer has no proof in your documents.")
    negative = [number for quote in answer.citations for number in quote.negative]
    for number in find_lost_minus(answer.text, negative):
        show(f"Warning: the source has a minus sign at {number}, the answer has not.")
    if answer.citations:
        show("")
        show("Source:" if len(answer.citations) == 1 else "Sources:")
    for citation in answer.citations:
        show_citation(citation)
    similar = find_similar(answer.citations, matches)
    if similar:
        show("")
        show("Other files you may have meant:")
    for match in similar:
        show_places(match)
    # A warning matters even if the model did not use the file.
    warnings = [
        f"Warning: {match.document.filename} {warning}"
        for match in one_per_file([*passages, *similar])
        for warning in match.document.warnings
    ]
    if warnings:
        show("")
    for warning in warnings:
        show(warning)


def one_per_file(matches: Iterable[Match]) -> list[Match]:
    """Return the first match of every file."""
    first: dict[str, Match] = {}
    for match in matches:
        first.setdefault(match.originals[0].fingerprint, match)
    return list(first.values())


def show_citation(citation: Citation) -> None:
    """Show a quote as it is in the file, and where it was found."""
    # One line, so that a document cannot imitate the list of sources.
    show(f'"{citation.text}"')
    if citation.match is None:
        show("  Not found in your documents.")
        return
    place = [f"page {citation.page}"] if citation.page else []
    place += [f'section "{citation.heading}"'] if citation.heading else []
    show_places(citation.match, place)
    if citation.unclear_dash:
        show("  This dash can be a minus sign.")
    if UNREADABLE in citation.text:
        show(f"  This quote has text that cannot be read, shown as {UNREADABLE}.")


def show_places(match: Match, place: Iterable[str] = ()) -> None:
    """Show the name of a file and every path where it was found.

    The place says where something is inside the file, such as its page.
    """
    show(", ".join([match.document.filename, *place]))
    for original in match.originals:
        # The date is that of the import. The file may have changed since then.
        date = format_date(original.modified).removeprefix("on ")
        show(f"  imported from {original.path}, last changed on {date}")


def show_file(ranked: list[tuple[int, Match]]) -> None:
    """Show a file with its places, its warnings and the passages found in it."""
    document = ranked[0][1].document
    show_places(ranked[0][1])
    for warning in document.warnings:
        show(f"  Warning: {document.filename} {warning}")
    for rank, match in ranked:
        chunk = match.chunk
        place = [f"page {chunk.page}"] if chunk.page else []
        # A passage can go on into the next sections.
        place += [f'starts in section "{chunk.heading}"'] if chunk.heading else []
        show(f"  {rank}. {', '.join(place) or 'passage'}")
        for line in chunk.text.splitlines():
            show(f"     {line}")
    show("")


def fail(message: str) -> None:
    show(f"Error: {message}", sys.stderr)
    sys.exit(1)


def show(text: str, stream=None) -> None:
    """Print one line, without anything that could control the terminal."""
    stream = stream or sys.stdout
    # Keep every space, so that a path can be copied.
    text = "".join(" " if character.isspace() else character for character in text)
    line = "".join(
        character
        for character in text
        # Control, invisible formatting and invalid characters.
        if unicodedata.category(character) not in ("Cc", "Cf", "Cs")
    )
    # Some terminals cannot show every character, such as those of Windows.
    encoding = stream.encoding or "utf-8"
    print(line.encode(encoding, "replace").decode(encoding), file=stream, flush=True)


if __name__ == "__main__":
    main()
