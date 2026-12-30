"""Read the user's settings, and say where Zambeel keeps its files."""

import os
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    """The settings, with the values used when the file does not set them."""

    embedding_model: str = "bge-m3"
    language_model: str = "qwen3.5:9b"


def config_path() -> Path:
    """Return where the settings file is expected on this system."""
    if sys.platform == "win32":
        folder = windows_folder("APPDATA", "Roaming")
    else:
        folder = Path.home() / ".config"
    return folder / "zambeel" / "config.toml"


def database_path() -> Path:
    """Return where the database is on this system."""
    if sys.platform == "win32":
        folder = windows_folder("LOCALAPPDATA", "Local")
    else:
        folder = Path.home() / ".local" / "share"
    return folder / "zambeel" / "zambeel.db"


def windows_folder(variable: str, usual_name: str) -> Path:
    """Return a Windows folder for programs, or its usual place if it is not set."""
    return Path(os.environ.get(variable) or Path.home() / "AppData" / usual_name)


def load_config(path: Path) -> Config:
    """Read the settings file, or use the defaults if there is none."""
    try:
        # Some Windows editors add an invisible mark that "utf-8-sig" removes.
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return Config()
    except UnicodeDecodeError as error:
        raise ValueError(f"{path}: save this file as UTF-8") from error

    try:
        settings = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"{path}: {error}") from error

    for name, value in settings.items():
        if name not in Config.__dataclass_fields__:
            raise ValueError(f"{path}: unknown setting '{name}'")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{path}: '{name}' must be a text in quotes")
    return Config(**settings)
