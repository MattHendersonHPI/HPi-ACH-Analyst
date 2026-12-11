"""The open project, its file path, and whether it has unsaved edits.

Pages edit the project object and call ``touch``. They do not write files.
Saving and replacing the project are the main window's job, so prompts stay
in one place.
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from ach_analyst.models import Project
from ach_analyst.settings import Settings


class Session(QObject):
    # The open project was replaced (new, open, example, reset).
    project_changed = pyqtSignal()
    # The open project was edited. Editors must not rebuild themselves on this.
    data_changed = pyqtSignal()
    # Path, dirty flag, or saved time changed.
    persistence_changed = pyqtSignal()

    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.project = Project.new_blank()
        self.path: Path | None = None
        self.dirty = False
        self.saved_at: str | None = None

    def touch(self) -> None:
        from ach_analyst.textutil import now_iso

        self.project.modified = now_iso()
        self.dirty = True
        self.data_changed.emit()
        self.persistence_changed.emit()

    def replace(
        self,
        project: Project,
        path: Path | None,
        *,
        dirty: bool,
        saved_at: str | None,
    ) -> None:
        self.project = project
        self.path = Path(path) if path else None
        self.dirty = dirty
        self.saved_at = saved_at
        self.project_changed.emit()
        self.persistence_changed.emit()

    def note_saved(self, path: Path, saved_at: str) -> None:
        self.path = Path(path)
        self.saved_at = saved_at
        self.dirty = False
        self.persistence_changed.emit()
