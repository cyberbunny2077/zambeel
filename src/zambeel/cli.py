"""Command-line interface for Zambeel."""

import argparse
import sqlite3
import sys
import unicodedata
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

from zambeel.config import config_path, database_path, load_config
from zambeel.embeddings import OllamaEmbedder
from zambeel.importer import import_file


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

    arguments = parser.parse_args()
    if arguments.command is None:
        parser.print_help()
        return
    try:
        run_import(arguments.file)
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


def format_date(seconds: float) -> str:
    try:
        return datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M")
    except (OSError, OverflowError, ValueError):
        # A file can have an impossible date.
        return "on an unknown date"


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
