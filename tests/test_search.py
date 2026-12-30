"""Tests for the search command, with a fake model."""

import os
import shutil
from datetime import datetime
from pathlib import Path

import docx
import pytest
from docx.oxml import OxmlElement

from zambeel import cli
from zambeel.config import Config
from zambeel.embeddings import FakeEmbedder
from zambeel.importer import import_file
from zambeel.storage import SqliteStorage

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def database(tmp_path):
    return tmp_path / "data" / "zambeel.db"


@pytest.fixture
def search(database, monkeypatch, capsys):
    """Run the search command, and return what it prints."""

    def run_command(question):
        monkeypatch.setattr("sys.argv", ["zambeel", "search", question])
        monkeypatch.setattr(cli, "load_config", lambda path: Config())
        monkeypatch.setattr(cli, "database_path", lambda: database)
        monkeypatch.setattr(cli, "OllamaEmbedder", lambda name: FakeEmbedder())
        cli.main()
        return capsys.readouterr().out

    return run_command


def add_word(database, path, *texts, comment=False):
    path.parent.mkdir(exist_ok=True)
    word = docx.Document()
    for text in texts:
        run = word.add_paragraph(text).add_run()
    if comment:
        word.add_comment(run, text="A note")
        run._r.append(OxmlElement("w:ins"))
    word.save(path)
    import_file(path, FakeEmbedder, database)
    return path


def test_passage_is_shown_with_its_page_and_heading(database, search):
    import_file(FIXTURES / "mietvertrag.pdf", FakeEmbedder, database)
    output = search("Für Hunde und Katzen ist die vorherige schriftliche Zustimmung")
    assert output.startswith("Most likely file:\n\nmietvertrag.pdf\n")
    assert '\n  1. page 2, starts in section "§ 8 Tierhaltung"\n' in output
    assert "     1. " in output
    assert "Other files" not in output
    # Five passages, each with its rank.
    assert all(f"\n  {rank}. page " in output for rank in range(1, 6))


def test_every_place_is_shown_with_its_date(tmp_path, database, search):
    first = add_word(database, tmp_path / "2024" / "rent.docx", "The rent is due.")
    second = tmp_path / "2025" / "copy.docx"
    second.parent.mkdir()
    shutil.copy(first, second)
    for path, year in ((first, 2024), (second, 2025)):
        noon = datetime(year, 3, 1, 12).timestamp()
        os.utime(path, (noon, noon))
        import_file(path, FakeEmbedder, database)
    assert (
        f"copy.docx\n"
        f"  imported from {second}, last changed on 2025-03-01 12:00\n"
        f"  imported from {first}, last changed on 2024-03-01 12:00\n"
    ) in search("rent")


def test_most_likely_file_comes_first(tmp_path, database, search):
    add_word(database, tmp_path / "2025" / "policy.docx", "In 2025 the loan is 21 days")
    add_word(database, tmp_path / "2024" / "policy.docx", "In 2024 the loan is 14 days")
    output = search("In 2024 the loan is")
    likely, others = output.split("Other files you may have meant:")
    assert "1. passage\n     In 2024 the loan is 14 days\n" in likely
    assert "2025" not in likely
    assert "2. passage\n     In 2025 the loan is 21 days\n" in others


def test_year_in_the_filename_helps_to_find_a_passage(tmp_path, database, search):
    for year, days in ((2024, 14), (2025, 21)):
        path = tmp_path / "a" / f"rules {year} library.docx"
        add_word(database, path, f"The loan lasts {days} days")
    for year, days in ((2024, 14), (2025, 21)):
        output = search(f"loan rules {year}")
        assert f"  1. passage\n     The loan lasts {days} days\n" in output
        # The name is only part of the vector, not of the passage.
        assert f"\n     rules {year}" not in output


def test_older_version_of_a_file_shows_its_own_date(tmp_path, database, search):
    path = tmp_path / "a" / "scan.docx"
    for hour, rent in ((9, 900), (10, 950)):
        add_word(database, path, f"The rent is {rent} euros")
        time = datetime(2024, 3, 1, hour).timestamp()
        os.utime(path, (time, time))
        import_file(path, FakeEmbedder, database)
    likely, other = search("The rent is 900 euros").split("Other files")
    assert f"imported from {path}, last changed on 2024-03-01 09:00\n" in likely
    assert f"imported from {path}, last changed on 2024-03-01 10:00\n" in other


def test_passages_of_one_file_stay_together(tmp_path, database, search):
    """The files are A, B, A in the order of their passages."""
    filler = " ".join(["filler"] * 100)
    add_word(database, tmp_path / "a" / "a.docx", f"loan loan {filler}", filler)
    add_word(database, tmp_path / "a" / "b.docx", f"loan {filler}")
    output = search("loan")
    assert output.count("\na.docx\n") == output.count("\nb.docx\n") == 1
    likely, other = output.split("Other files")
    assert "  1. " in likely and "  3. " in likely
    assert "  2. " in other


def test_all_warnings_are_shown_every_time(tmp_path, database, search):
    path = tmp_path / "a" / "rent.docx"
    add_word(database, path, "The rent is due.", comment=True)
    for _ in range(2):
        output = search("rent")
        assert "Warning: rent.docx contains tracked changes" in output
        assert "Warning: rent.docx contains comments that were not read\n" in output


def test_stored_text_cannot_control_the_terminal(tmp_path, database, search):
    add_word(database, tmp_path / "a" / "rent.docx", "The rent\u202e is due.", "Pay.")
    assert "     The rent is due.\n     Pay.\n" in search("rent")


def test_missing_documents_and_empty_question_are_reported(database, search, capsys):
    for question, message in (("rent", "no documents are stored yet"), (" ", "empty")):
        with pytest.raises(SystemExit):
            search(question)
        assert message in capsys.readouterr().err
    assert not database.exists()

    # A first import that failed leaves an empty database.
    database.parent.mkdir()
    SqliteStorage(database, FakeEmbedder.model).close()
    with pytest.raises(SystemExit):
        search("rent")
    assert "no documents are stored yet" in capsys.readouterr().err
