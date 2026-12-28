"""Tests for reading the settings file."""

import pytest

from zambeel.config import Config, config_path, load_config


def test_defaults_are_used_without_a_file(tmp_path):
    config = load_config(tmp_path / "missing.toml")
    assert config == Config(embedding_model="qwen3-embedding:0.6b")


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_model_name_comes_from_the_file(tmp_path, encoding):
    path = tmp_path / "config.toml"
    path.write_text('embedding_model = "bge-m3"\n', encoding=encoding)
    assert load_config(path).embedding_model == "bge-m3"


@pytest.mark.parametrize(
    "text, message",
    [
        ('embeding_model = "bge-m3"', "unknown setting 'embeding_model'"),
        ("embedding_model = 3", "must be a text"),
        ("embedding_model = bge-m3", "config.toml"),
    ],
    ids=["misspelled name", "not a text", "missing quotes"],
)
def test_mistakes_in_the_file_are_reported(tmp_path, text, message):
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_config(path)


def test_wrong_encoding_is_reported(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('embedding_model = "bge-m3"', encoding="utf-16")
    with pytest.raises(ValueError, match="config.toml: save this file as UTF-8"):
        load_config(path)


def test_settings_file_has_its_own_folder():
    assert config_path().parts[-2:] == ("zambeel", "config.toml")
