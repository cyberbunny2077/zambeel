"""Tests for importing files, from the command to the database."""

import os
import shutil
import stat
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime
from pathlib import Path

import docx
import pytest
from docx.oxml import OxmlElement

from zambeel import cli, importer
from zambeel.chunks import split_document
from zambeel.config import Config
from zambeel.embeddings import FakeEmbedder
from zambeel.importer import add_context, find_paths, import_file
from zambeel.readers import read_document
from zambeel.storage import SqliteStorage

FIXTURES = Path(__file__).parent / "fixtures"
DOCUMENTS = [
    "employment_contract.pdf",
    "gym_membership.docx",
    "haftpflichtversicherung.docx",
    "mietvertrag.pdf",
]
TABLES = [
    "documents",
    "originals",
    "pages",
    "headings",
    "warnings",
    "chunks",
    "vectors",
]


class BrokenEmbedder(FakeEmbedder):
    def embed(self, texts):
        raise RuntimeError("Ollama took too long to answer")


@pytest.fixture
def database(tmp_path):
    return tmp_path / "data" / "zambeel.db"


@pytest.fixture
def run(database, monkeypatch, capsys):
    """Run the import command with a fake model, and return what it prints."""

    def run_command(path, embedder=FakeEmbedder):
        monkeypatch.setattr("sys.argv", ["zambeel", "import", str(path)])
        monkeypatch.setattr(cli, "load_config", lambda path: Config())
        monkeypatch.setattr(cli, "database_path", lambda: database)
        monkeypatch.setattr(cli, "OllamaEmbedder", lambda name: embedder())
        cli.main()
        return capsys.readouterr().out

    return run_command


def write_word(path, text, comment=False):
    word = docx.Document()
    run = word.add_paragraph(text).add_run()
    if comment:
        word.add_comment(run, text="A note")
        run._r.append(OxmlElement("w:ins"))
    word.save(path)
    return path


def count_rows(database):
    with closing(SqliteStorage(database, FakeEmbedder.model)) as storage:
        return {
            table: storage.connection.execute(
                f"SELECT count(*) FROM {table}"
            ).fetchone()[0]
            for table in TABLES
        }


def search(database, question):
    with closing(SqliteStorage(database, FakeEmbedder.model)) as storage:
        return storage.find_closest(FakeEmbedder().embed([question])[0], limit=50)


def test_all_documents_are_imported_only_once(database):
    for name in DOCUMENTS:
        result = import_file(FIXTURES / name, FakeEmbedder, database)
        assert result.earlier_places == []
    first = count_rows(database)
    assert first["documents"] == 4
    assert first["chunks"] == first["vectors"] > 4

    for name in DOCUMENTS:
        result = import_file(FIXTURES / name, FakeEmbedder, database)
        assert result.earlier_places == [FIXTURES / name]
        assert result.namesakes == []
    assert count_rows(database) == first


def test_imported_passage_can_be_found(database):
    path = FIXTURES / "gym_membership.docx"
    import_file(path, FakeEmbedder, database)
    matches = search(database, "During a pause, the member pays €5.00 per month")
    assert any("2. During a pause" in match.chunk.text for match in matches)
    assert matches[0].document.filename == path.name


def test_context_is_the_filename_and_the_title(tmp_path):
    document = read_document(FIXTURES / "biblioteca_2024.docx")
    chunk = split_document(document)[1]
    start = "biblioteca_2024.docx\nRegulile bibliotecii\n\n"
    assert add_context(document, chunk) == start + chunk.text

    without_title = read_document(write_word(tmp_path / "rent.docx", "Pay."))
    (chunk,) = split_document(without_title)
    assert add_context(without_title, chunk) == "rent.docx\n\n\nPay.\n"


def find_places(database):
    """Return every stored path with its last modified date."""
    with closing(SqliteStorage(database, FakeEmbedder.model)) as storage:
        rows = storage.connection.execute("SELECT path, modified FROM originals")
        return {Path(os.fsdecode(path)): modified for path, modified in rows}


def set_date(path, *date):
    seconds = datetime(*date).timestamp()
    os.utime(path, (seconds, seconds))
    return seconds


def test_same_content_in_two_folders_is_stored_once_with_both_places(
    tmp_path, run, database
):
    paths = [tmp_path / year / "policy.docx" for year in ("2024", "2025")]
    for path in paths:
        path.parent.mkdir()
    write_word(paths[0], "The rent is 900 euros.")
    shutil.copy(paths[0], paths[1])
    dates = [set_date(paths[0], 2024, 3, 1), set_date(paths[1], 2025, 4, 2)]
    assert "Stored policy.docx" in run(paths[0])
    output = run(paths[1])
    assert "The content of policy.docx was already stored (1 passage).\n" in output
    assert "this place was added.\n" in output
    kept = f"for these places, which are kept:\n- {paths[0]}\n"
    assert output.endswith(kept)
    output = run(paths[1])
    assert "Read policy.docx again" in output
    assert output.endswith(kept)
    assert len(search(database, "rent")) == 1
    assert find_places(database) == dict(zip(paths, dates, strict=True))


def test_one_file_is_stored_as_one_place(tmp_path, database):
    path = write_word(tmp_path / "rent.docx", "The rent is 900 euros.")
    (tmp_path / "2024").mkdir()
    import_file(path, FakeEmbedder, database)
    detour = tmp_path / "2024" / ".." / "rent.docx"
    assert import_file(detour, FakeEmbedder, database).paths == [path]
    assert list(find_places(database)) == [path]


def link_folder(link, folder):
    if sys.platform == "win32":
        # A junction is a link to a folder that needs no special rights.
        import _winapi

        _winapi.CreateJunction(str(folder), str(link))
    else:
        link.symlink_to(folder)


NEEDS_FILE_LINKS = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows restricts links to files"
)


@pytest.mark.parametrize(
    "linked", [pytest.param("file", marks=NEEDS_FILE_LINKS), "folder"]
)
def test_link_and_real_file_are_both_stored(tmp_path, run, database, linked):
    (tmp_path / "2024").mkdir()
    path = write_word(tmp_path / "2024" / "rent.docx", "The rent is 900 euros.")
    if linked == "file":
        (tmp_path / "2025").mkdir()
        # The name of the link does not have to say what kind of file it is.
        link = tmp_path / "2025" / "current"
        link.symlink_to(path)
    else:
        link_folder(tmp_path / "2025", tmp_path / "2024")
        link = tmp_path / "2025" / "rent.docx"

    assert "Stored rent.docx" in run(path)
    output = run(link)
    assert "this place was added.\n" in output
    assert f"{link} is a link to {path}. Both places are stored.\n" in output
    assert "Read rent.docx again" in run(link)
    assert set(find_places(database)) == {path, link}

    # Importing the real file again keeps the link.
    assert run(path).endswith(f"which are kept:\n- {link}\n")
    assert set(find_places(database)) == {path, link}
    assert count_rows(database)["documents"] == 1


def test_other_ways_to_write_a_path_are_not_links(tmp_path, monkeypatch):
    """Windows can write "C:\\Users\\Maximilian" as "C:\\Users\\MAXIMI~1"."""
    real = tmp_path / "Maximilian" / "rent.docx"
    monkeypatch.setattr(Path, "resolve", lambda self: real)
    assert find_paths(tmp_path / "MAXIMI~1" / "rent.docx") == [real]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows handles '..' itself")
def test_misleading_detour_through_a_link_is_not_stored(tmp_path, database):
    """After a link to a folder, ".." leads to the parent of the real folder."""
    (tmp_path / "real" / "folder").mkdir(parents=True)
    path = write_word(tmp_path / "real" / "rent.docx", "The rent is 900 euros.")
    write_word(tmp_path / "rent.docx", "This is another file.")
    (tmp_path / "link").symlink_to(tmp_path / "real" / "folder")
    import_file(tmp_path / "link" / ".." / "rent.docx", FakeEmbedder, database)
    assert list(find_places(database)) == [path]


@NEEDS_FILE_LINKS
def test_link_that_leads_to_another_file_is_reported(tmp_path, run, database):
    link = tmp_path / "current.docx"
    for rent in (900, 950):
        path = write_word(tmp_path / f"{rent}.docx", f"The rent is {rent} euros.")
        link.unlink(missing_ok=True)
        link.symlink_to(path)
        output = run(link)
    assert f"- {link} (other content was found at this path before)" in output


def test_file_that_changes_while_it_is_read_is_refused(
    tmp_path, database, monkeypatch
):
    path = write_word(tmp_path / "scan.docx", "The rent is 900 euros.")

    def read_and_change(path):
        document = read_document(path)
        write_word(path, "The rent is 950 euros.")
        return document

    monkeypatch.setattr(importer, "read_document", read_and_change)
    with pytest.raises(RuntimeError, match="changed while it was being read"):
        import_file(path, FakeEmbedder, database)
    assert not database.exists()


def test_renamed_file_is_stored_once_with_its_new_name(tmp_path, database):
    old = write_word(tmp_path / "old.docx", "The rent is 900 euros.")
    import_file(old, FakeEmbedder, database)
    new = old.rename(tmp_path / "new.docx")
    assert import_file(new, FakeEmbedder, database).earlier_places == [old]
    (match,) = search(database, "rent")
    assert match.document.filename == "new.docx"
    assert set(find_places(database)) == {new, old}


@pytest.mark.parametrize("name", ["invoice.docx", "INVOICE.docx"])
def test_same_name_with_other_content_is_another_document(
    tmp_path, run, database, name
):
    paths = [tmp_path / "2024" / "invoice.docx", tmp_path / "2025" / name]
    for path, rent in zip(paths, (900, 950), strict=True):
        path.parent.mkdir()
        write_word(path, f"The rent is {rent} euros.")
    set_date(paths[0], 2024, 3, 1, 12)

    assert "Also stored" not in run(paths[0])
    output = run(paths[1])
    assert f"Stored {name} (1 passage).\n" in output
    assert "same name but other content (nothing changed):\n" in output
    assert f"- {paths[0]}, last changed 2024-03-01 12:00\n" in output
    texts = {match.document.text for match in search(database, "rent")}
    assert texts == {"The rent is 900 euros.\n", "The rent is 950 euros.\n"}


def test_names_of_all_places_are_compared(tmp_path, database):
    """One content can have several names, such as a scan and its renamed copy."""
    folders = [tmp_path / name for name in ("a", "b", "c")]
    for folder in folders:
        folder.mkdir()
    scan = write_word(folders[0] / "scan.docx", "The rent is 900 euros.")
    copy = folders[1] / "K\u00dcNDIGUNG.docx"
    shutil.copy(scan, copy)
    for path in (scan, copy):
        import_file(path, FakeEmbedder, database)

    letter = folders[2] / "K\u00fcndigung.docx"
    names = [
        ("scan.docx", {scan}),
        (letter.name, {copy}),
        # The same name, but with "u" and two dots as separate characters.
        ("Ku\u0308ndigung.docx", {copy, letter}),
    ]
    for name, expected in names:
        other = write_word(folders[2] / name, f"This is another {name}.")
        result = import_file(other, FakeEmbedder, database)
        assert {namesake.path for namesake in result.namesakes} == expected


def test_edited_file_is_another_document(tmp_path, run, database):
    path = tmp_path / "scan.docx"
    for hour, rent in ((9, 900), (10, 950), (11, 1000)):
        write_word(path, f"The rent is {rent} euros.")
        set_date(path, 2024, 3, 1, hour)
        output = run(path)
    note = "(other content was found at this path before)"
    earlier = f"- {path} {note}, last changed 2024-03-01"
    assert f"{earlier} 10:00\n{earlier} 09:00\n" in output
    texts = {match.document.text for match in search(database, "rent")}
    assert texts == {f"The rent is {rent} euros.\n" for rent in (900, 950, 1000)}


def test_impossible_date_is_not_a_problem():
    assert cli.format_date(1e30) == "on an unknown date"


def test_failed_import_changes_nothing(database):
    path = FIXTURES / "gym_membership.docx"
    with pytest.raises(RuntimeError):
        import_file(path, BrokenEmbedder, database)
    assert set(count_rows(database).values()) == {0}

    import_file(path, FakeEmbedder, database)
    before = count_rows(database)
    with pytest.raises(RuntimeError):
        import_file(path, BrokenEmbedder, database)
    assert count_rows(database) == before


def test_failed_replacement_keeps_the_old_version(database, monkeypatch):
    path = FIXTURES / "gym_membership.docx"
    import_file(path, FakeEmbedder, database)
    before = count_rows(database)
    # The old version is already deleted when the missing vector is noticed.
    monkeypatch.setattr(FakeEmbedder, "embed", lambda self, texts: [[1.0] * 64])
    with pytest.raises(ValueError):
        import_file(path, FakeEmbedder, database)
    assert count_rows(database) == before


def test_nothing_is_saved_if_the_list_of_names_fails(database, monkeypatch):
    def fail(self, originals):
        raise ValueError("a stored path cannot be read")

    monkeypatch.setattr(SqliteStorage, "find_namesakes", fail)
    with pytest.raises(ValueError):
        import_file(FIXTURES / "gym_membership.docx", FakeEmbedder, database)
    assert set(count_rows(database).values()) == {0}


def test_warnings_are_printed_and_stored(tmp_path, run, database):
    path = write_word(tmp_path / "rent.docx", "The rent is 900 euros.", comment=True)
    warnings = (
        "contains tracked changes, read as if all were accepted",
        "contains comments that were not read",
    )
    output = run(path)
    for warning in warnings:
        assert f"Warning: rent.docx {warning}\n" in output
    (match,) = search(database, "rent")
    assert match.document.warnings == warnings

    assert "replaced its stored text" in run(path)
    assert count_rows(database)["warnings"] == 2


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has other permissions")
def test_database_is_private(database):
    database.parent.mkdir(mode=0o755)
    database.touch(mode=0o644)
    import_file(FIXTURES / "gym_membership.docx", FakeEmbedder, database)
    assert stat.S_IMODE(database.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(database.stat().st_mode) == 0o600


@pytest.mark.skipif(sys.platform != "linux", reason="only Linux allows these names")
@pytest.mark.parametrize(
    "name, shown",
    [
        (b"rent\xff.docx", "rent\ufffd.docx"),
        (b"rent\x1b[31m\n.docx", "rent[31m .docx"),
    ],
    ids=["not valid text", "control characters"],
)
def test_unusual_filename_is_handled(tmp_path, run, database, name, shown):
    path = tmp_path / os.fsdecode(name)
    shutil.copy(FIXTURES / "gym_membership.docx", path)
    assert f"Stored {shown} (" in run(path)
    assert list(find_places(database)) == [path]


@pytest.mark.parametrize(
    "name, message",
    [
        ("missing.pdf", "missing.pdf: file not found"),
        ("notes.txt", "notes.txt: only PDF and DOCX files are supported"),
        ("damaged.pdf", "damaged.pdf: it cannot be read"),
    ],
)
def test_wrong_file_is_reported_and_creates_no_database(
    tmp_path, run, database, capsys, name, message
):
    if name != "missing.pdf":
        (tmp_path / name).write_text("Notes", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        run(tmp_path / name)
    assert exit_info.value.code == 1
    error = capsys.readouterr().err
    assert error.startswith("Error: ")
    assert message in error
    assert not database.exists()


def test_problems_with_ollama_and_the_database_are_reported(run, database, capsys):
    path = FIXTURES / "gym_membership.docx"
    with pytest.raises(SystemExit):
        run(path, BrokenEmbedder)
    assert "Error: Ollama took too long to answer\n" in capsys.readouterr().err

    database.write_text("These are my notes. " * 100, encoding="utf-8")
    with pytest.raises(SystemExit):
        run(path)
    assert "is not a Zambeel database" in capsys.readouterr().err


def test_spaces_in_a_path_are_kept(capsys):
    cli.show("- /2024  old/scan.pdf")
    assert capsys.readouterr().out == "- /2024  old/scan.pdf\n"


def test_output_works_if_the_terminal_lacks_a_character(tmp_path, monkeypatch):
    with (tmp_path / "output.txt").open("w", encoding="cp1252") as stream:
        cli.show("☑ Größe\u202e \x1b[31m", stream)
    assert (tmp_path / "output.txt").read_text(encoding="cp1252") == "? Größe [31m\n"
