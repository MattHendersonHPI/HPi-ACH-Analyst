"""Local preferences: library folder, theme, and window geometry.

Stored as JSON under the user's application-data folder. There is no account
and no network call. Tests pass their own path so they do not touch a real
analyst's settings.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


CONFIG_DIR_NAME = "HPi ACH Analyst"
LEGACY_CONFIG_DIR_NAME = "ACHAnalyst"
PROJECT_FOLDER_NAME = "HPi ACH Analyst"


def _config_parent() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home())
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    return Path.home() / ".config"


def config_dir() -> Path:
    """Settings folder. A previous ACH Analyst install is copied forward once."""
    folder = _config_parent() / CONFIG_DIR_NAME
    legacy = _config_parent() / LEGACY_CONFIG_DIR_NAME / "settings.json"
    destination = folder / "settings.json"
    if not destination.exists() and legacy.is_file():
        try:
            folder.mkdir(parents=True, exist_ok=True)
            destination.write_text(legacy.read_text(encoding="utf-8-sig"), encoding="utf-8")
        except OSError:
            return legacy.parent
    return folder


def default_project_folder() -> Path:
    documents = Path.home() / "Documents"
    if documents.is_dir():
        return documents / PROJECT_FOLDER_NAME
    return Path.home() / PROJECT_FOLDER_NAME


class Settings:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.theme = "dark"
        self.project_folder = str(default_project_folder())
        self.geometry_hex = ""
        self.maximized = False
        self.last_page = 0
        self.last_project_path = ""

    @classmethod
    def load(cls, path: Path | None = None) -> Settings:
        path = Path(path) if path else config_dir() / "settings.json"
        settings = cls(path)
        if not path.exists():
            return settings
        try:
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            return settings
        if not isinstance(raw, dict):
            return settings
        settings.theme = raw.get("theme") if raw.get("theme") in ("dark", "light") else "dark"
        folder = raw.get("project_folder")
        if isinstance(folder, str) and folder.strip():
            settings.project_folder = folder
        geometry = raw.get("geometry_hex")
        if isinstance(geometry, str):
            settings.geometry_hex = geometry
        settings.maximized = bool(raw.get("maximized"))
        try:
            settings.last_page = int(raw.get("last_page") or 0)
        except (TypeError, ValueError):
            settings.last_page = 0
        last_project = raw.get("last_project_path")
        if isinstance(last_project, str):
            settings.last_project_path = last_project
        return settings

    def save(self) -> None:
        payload = {
            "theme": self.theme,
            "project_folder": self.project_folder,
            "geometry_hex": self.geometry_hex,
            "maximized": self.maximized,
            "last_page": self.last_page,
            "last_project_path": self.last_project_path,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def ensure_project_folder(self) -> str | None:
        """Create the library folder. Return an error string if that fails."""
        folder = Path(self.project_folder)
        try:
            folder.mkdir(parents=True, exist_ok=True)
            return None
        except OSError as first_error:
            fallback = Path.home() / PROJECT_FOLDER_NAME
            try:
                fallback.mkdir(parents=True, exist_ok=True)
            except OSError as second_error:
                return (
                    f"Could not create the project folder {folder}. {first_error} "
                    f"The fallback folder also failed. {second_error}"
                )
            self.project_folder = str(fallback)
            return None
