"""Read and write one JSON file per project.

Saves write a temporary file in the same folder and then replace the target.
A crash mid-save leaves the previous file intact. Nothing is sent off the machine.
"""

from __future__ import annotations

import json
from pathlib import Path

from ach_analyst.constants import APP_NAME, SCHEMA_ID, SCHEMA_VERSION
from ach_analyst.models import Project
from ach_analyst.textutil import now_iso, suggest_filename


class StorageError(Exception):
    """A project file could not be read or written. The message is for the analyst."""


def save_project_file(path: Path, project: Project) -> str:
    """Write ``project`` to ``path``. Return the timestamp stored in the file."""
    path = Path(path)
    saved_at = now_iso()
    project.modified = saved_at
    envelope = {
        "format": SCHEMA_ID,
        "version": SCHEMA_VERSION,
        "saved_at": saved_at,
        "project": project.to_dict(),
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(
            json.dumps(envelope, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(path)
    except OSError as exc:
        temporary = path.with_name(path.name + ".tmp")
        if temporary.exists():
            try:
                temporary.unlink()
            except OSError:
                pass
        raise StorageError(f"Could not save {path.name}. {exc}") from exc
    return saved_at


def load_project_file(path: Path) -> tuple[Project, str | None, list[str]]:
    """Return the project, the file's saved-at stamp, and any warnings."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise StorageError(f"Could not read {path.name}. {exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StorageError(
            f"{path.name} is not valid JSON ({exc.msg}, line {exc.lineno})."
        ) from exc
    if not isinstance(raw, dict):
        raise StorageError(f"{path.name} is not an {APP_NAME} project file.")
    format_id = raw.get("format")
    if format_id != SCHEMA_ID:
        raise StorageError(f"{path.name} is not an {APP_NAME} project file.")
    try:
        version = int(raw.get("version") or 0)
    except (TypeError, ValueError) as exc:
        raise StorageError(f"{path.name} has an unreadable file version.") from exc
    if version > SCHEMA_VERSION:
        raise StorageError(
            f"{path.name} was written by a newer {APP_NAME} (file version {version}). "
            f"This program reads version {SCHEMA_VERSION}."
        )
    if version < 1:
        raise StorageError(f"{path.name} has an unsupported file version.")
    project_raw = raw.get("project")
    if not isinstance(project_raw, dict):
        raise StorageError(f"{path.name} is missing the project data.")
    try:
        project, warnings = Project.from_dict(project_raw)
    except (TypeError, ValueError) as exc:
        raise StorageError(f"{path.name} could not be read. {exc}") from exc
    saved_at = raw.get("saved_at")
    if saved_at is not None:
        saved_at = str(saved_at)
    return project, saved_at, warnings


def list_project_files(folder: Path) -> tuple[list[dict], list[str]]:
    """Summaries of readable projects in ``folder``, plus warning strings.

    Each summary has path, title, question, modified, example_key.
    Unreadable JSON files are reported and skipped so one bad file does not
    hide the rest of the library.
    """
    folder = Path(folder)
    summaries: list[dict] = []
    warnings: list[str] = []
    if not folder.exists():
        return summaries, [f"The folder does not exist: {folder}"]
    try:
        paths = sorted(folder.glob("*.json"), key=lambda item: item.name.lower())
    except OSError as exc:
        return summaries, [f"Could not list {folder}. {exc}"]
    for path in paths:
        if not path.is_file():
            continue
        try:
            project, _saved_at, file_warnings = load_project_file(path)
        except StorageError as exc:
            warnings.append(str(exc))
            continue
        warnings.extend(file_warnings)
        summaries.append(
            {
                "path": path,
                "title": project.title,
                "question": project.question,
                "modified": project.modified,
                "example_key": project.example_key,
            }
        )
    summaries.sort(key=lambda item: (item["modified"] or "", item["title"].lower()), reverse=True)
    return summaries, warnings


def default_save_path(folder: Path, title: str) -> Path:
    """Pick a file name in ``folder`` that does not already exist."""
    folder = Path(folder)
    candidate = folder / suggest_filename(title)
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    for number in range(2, 1000):
        alternate = folder / f"{stem} {number}{candidate.suffix}"
        if not alternate.exists():
            return alternate
    return folder / suggest_filename(f"{title}-{now_iso()}")
