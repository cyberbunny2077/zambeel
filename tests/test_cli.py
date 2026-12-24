"""Tests for the command-line interface."""

from importlib.metadata import version

import pytest

from zambeel.cli import main


def test_version_prints_name_and_version(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["zambeel", "--version"])

    with pytest.raises(SystemExit) as exit_info:
        main()

    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"zambeel {version('zambeel')}\n"
