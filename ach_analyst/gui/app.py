"""Main window: navigation, file commands, and the status bar.

Pages edit the open project and call ``session.touch``. This window is the
only place that writes a file or asks what to do with unsaved changes.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ach_analyst.constants import APP_NAME
from ach_analyst.examples import build_example, example_catalog
from ach_analyst.export_md import write_markdown
from ach_analyst.export_pdf import write_pdf
from ach_analyst.gui.dialogs import (
    ask_save_discard_cancel,
    ask_yes_no,
    show_about,
    show_error,
    show_info,
    show_scoring_help,
    show_shortcut_help,
)
from ach_analyst.gui.evidence_page import EvidencePage
from ach_analyst.gui.hypotheses_page import HypothesesPage
from ach_analyst.gui.matrix_page import MatrixPage
from ach_analyst.gui.project_page import ProjectPage
from ach_analyst.gui.summary_page import SummaryPage
from ach_analyst.gui.theme import app_icon, apply_theme
from ach_analyst.gui.tutorial_page import TutorialPage
from ach_analyst.models import Project
from ach_analyst.session import Session
from ach_analyst.settings import Settings
from ach_analyst.storage import StorageError, default_save_path, load_project_file, save_project_file
from ach_analyst.textutil import format_stamp, suggest_filename

NAV_ITEMS = (
    "Projects",
    "Hypotheses",
    "Evidence",
    "Matrix",
    "Summary",
    "Tutorial",
)


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings | None = None):
        super().__init__()
        self.settings = settings or Settings.load()
        folder_error = self.settings.ensure_project_folder()
        self.session = Session(self.settings)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon())
        self.setMinimumSize(1100, 700)
        self.resize(1360, 860)

        self._nav_buttons: list[QPushButton] = []
        self._theme_actions: dict[str, QAction] = {}
        self._build_ui()
        self._build_menu()
        self._build_shortcuts()
        apply_theme(self.settings.theme)
        self._restore_geometry()
        self.session.project_changed.connect(self._on_project_changed)
        self.session.data_changed.connect(self._refresh_chrome)
        self.session.persistence_changed.connect(self._refresh_chrome)
        if folder_error:
            show_error(self, "Project folder", folder_error)
        self._restore_last_project()
        start = self.settings.last_page
        if not 0 <= start < self.stack.count():
            start = 0
        self.show_page(start, force=True)

    def _build_ui(self) -> None:
        shell = QWidget()
        row = QHBoxLayout(shell)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(12, 16, 12, 16)
        side.setSpacing(4)
        logo = _brand_logo()
        if logo is not None:
            side.addWidget(logo, alignment=Qt.AlignmentFlag.AlignLeft)
            side.addSpacing(8)
        brand = QLabel(APP_NAME)
        brand.setObjectName("brand")
        brand_sub = QLabel("Local analysis")
        brand_sub.setObjectName("brandSub")
        side.addWidget(brand)
        side.addWidget(brand_sub)
        side.addSpacing(16)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for index, name in enumerate(NAV_ITEMS):
            button = QPushButton(name)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._nav_group.addButton(button, index)
            button.clicked.connect(lambda checked=False, page=index: self.show_page(page))
            self._nav_buttons.append(button)
            side.addWidget(button)
        side.addStretch(1)
        self.theme_button = QPushButton("Light theme")
        self.theme_button.clicked.connect(self.toggle_theme)
        side.addWidget(self.theme_button)

        self.stack = QStackedWidget()
        self.project_page = ProjectPage(self.session, self)
        self.hypotheses_page = HypothesesPage(self.session, self)
        self.evidence_page = EvidencePage(self.session, self)
        self.matrix_page = MatrixPage(self.session, self)
        self.summary_page = SummaryPage(self.session, self)
        self.tutorial_page = TutorialPage(self.session, self)
        for page in (
            self.project_page,
            self.hypotheses_page,
            self.evidence_page,
            self.matrix_page,
            self.summary_page,
            self.tutorial_page,
        ):
            self.stack.addWidget(page)

        row.addWidget(sidebar)
        row.addWidget(self.stack, 1)
        self.setCentralWidget(shell)

        self.status_project = QLabel()
        self.status_file = QLabel()
        self.status_save = QLabel()
        self.statusBar().addWidget(self.status_project, 1)
        self.statusBar().addWidget(self.status_file, 2)
        self.statusBar().addPermanentWidget(self.status_save)
        self._refresh_chrome()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        new_action = file_menu.addAction("New project")
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self.new_project)
        open_action = file_menu.addAction("Open…")
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.open_project)
        file_menu.addSeparator()
        save_action = file_menu.addAction("Save")
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_project)
        save_as_action = file_menu.addAction("Save as…")
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self.save_project_as)
        file_menu.addSeparator()
        examples = file_menu.addMenu("Load example")
        for key, title, _blurb in example_catalog():
            action = examples.addAction(title)
            action.triggered.connect(lambda checked=False, example_key=key: self.load_example(example_key))
        reset_action = file_menu.addAction("Reset example")
        reset_action.triggered.connect(self.reset_example)
        file_menu.addSeparator()
        export_md = file_menu.addAction("Export Markdown…")
        export_md.triggered.connect(self.export_markdown)
        export_pdf = file_menu.addAction("Export PDF…")
        export_pdf.triggered.connect(self.export_pdf)
        file_menu.addSeparator()
        quit_action = file_menu.addAction("Exit")
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        quit_action.triggered.connect(self.close)

        view_menu = self.menuBar().addMenu("View")
        for index, name in enumerate(NAV_ITEMS):
            action = view_menu.addAction(name)
            action.setShortcut(QKeySequence(f"Ctrl+{index + 1}"))
            action.triggered.connect(lambda checked=False, page=index: self.show_page(page))
        view_menu.addSeparator()
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        for mode, label in (("dark", "Dark theme"), ("light", "Light theme")):
            action = view_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self.settings.theme == mode)
            theme_group.addAction(action)
            action.triggered.connect(lambda checked=False, chosen=mode: self.set_theme(chosen))
            self._theme_actions[mode] = action

        help_menu = self.menuBar().addMenu("Help")
        steps = help_menu.addAction("The eight steps")
        steps.setShortcut(QKeySequence.StandardKey.HelpContents)
        steps.triggered.connect(lambda: self.show_page(5))
        scoring = help_menu.addAction("How scoring works")
        scoring.triggered.connect(lambda: show_scoring_help(self))
        shortcuts = help_menu.addAction("Keyboard shortcuts")
        shortcuts.triggered.connect(lambda: show_shortcut_help(self))
        help_menu.addSeparator()
        about = help_menu.addAction(f"About {APP_NAME}")
        about.triggered.connect(lambda: show_about(self))

    def _build_shortcuts(self) -> None:
        # Menu shortcuts already cover the file commands. These keep Ctrl+1…6
        # working when a menu bar would not, and when focus is in the matrix.
        for index in range(len(NAV_ITEMS)):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
            shortcut.activated.connect(lambda page=index: self.show_page(page))

    def show_page(self, index: int, *, force: bool = False) -> None:
        if not 0 <= index < self.stack.count():
            return
        switching = force or self.stack.currentIndex() != index
        self._nav_buttons[index].setChecked(True)
        self.stack.setCurrentIndex(index)
        if switching:
            page = self.stack.widget(index)
            on_show = getattr(page, "on_show", None)
            if on_show:
                on_show()
        self.settings.last_page = index
        self._refresh_chrome()

    def _on_project_changed(self) -> None:
        self.show_page(self.stack.currentIndex(), force=True)

    def _refresh_chrome(self) -> None:
        project = self.session.project
        title = project.title.strip() or "Untitled project"
        marker = " *" if self.session.dirty else ""
        self.setWindowTitle(f"{title}{marker} — {APP_NAME}")
        state = "  ·  unsaved changes" if self.session.dirty else ""
        self.status_project.setText(title + state)
        if self.session.path:
            self.status_file.setText(str(self.session.path))
            self.status_file.setToolTip(str(self.session.path))
        else:
            self.status_file.setText("Not saved to a file")
            self.status_file.setToolTip("")
        if self.session.dirty:
            self.status_save.setText("Unsaved changes")
        elif self.session.saved_at:
            self.status_save.setText(f"Saved {format_stamp(self.session.saved_at)}")
        else:
            self.status_save.setText("New project")
        self.theme_button.setText("Light theme" if self.settings.theme == "dark" else "Dark theme")

    def confirm_continue(self) -> bool:
        if not self.session.dirty:
            return True
        choice = ask_save_discard_cancel(self, self.session.project.title)
        if choice == "cancel":
            return False
        if choice == "discard":
            return True
        return self.save_project()

    def new_project(self) -> None:
        if not self.confirm_continue():
            return
        self.session.replace(Project.new_blank(), None, dirty=False, saved_at=None)
        self.show_page(0, force=True)
        self.statusBar().showMessage("New project", 3000)

    def open_project(self) -> None:
        path, _selected = QFileDialog.getOpenFileName(
            self,
            "Open project",
            self.settings.project_folder,
            "ACH project (*.json)",
        )
        if path:
            self.open_path(Path(path))

    def open_path(self, path: Path) -> None:
        if not self.confirm_continue():
            return
        try:
            project, saved_at, warnings = load_project_file(path)
        except StorageError as exc:
            show_error(self, "Open failed", str(exc))
            return
        self.session.replace(project, path, dirty=False, saved_at=saved_at)
        self.settings.last_project_path = str(path)
        if warnings:
            self.statusBar().showMessage(warnings[0], 8000)
        else:
            self.statusBar().showMessage(f"Opened {path.name}", 4000)

    def save_project(self) -> bool:
        if self.session.path is None:
            return self.save_project_as()
        return self._write(self.session.path)

    def save_project_as(self) -> bool:
        suggested = default_save_path(Path(self.settings.project_folder), self.session.project.title)
        path, _selected = QFileDialog.getSaveFileName(
            self,
            "Save project",
            str(suggested),
            "ACH project (*.json)",
        )
        if not path:
            return False
        if not path.lower().endswith(".json"):
            path += ".json"
        return self._write(Path(path))

    def _write(self, path: Path) -> bool:
        try:
            saved_at = save_project_file(path, self.session.project)
        except StorageError as exc:
            show_error(self, "Save failed", str(exc))
            return False
        self.session.note_saved(path, saved_at)
        self.settings.last_project_path = str(path)
        self.statusBar().showMessage(f"Saved {path.name}", 4000)
        if self.stack.currentWidget() is self.project_page:
            self.project_page.on_show()
        return True

    def delete_project_file(self, path: Path) -> None:
        path = Path(path)
        if not path.exists():
            show_error(self, "Delete project", f"{path.name} is not in the folder anymore.")
            return
        if not ask_yes_no(self, "Delete project", f"Delete {path.name}? This removes the file from disk."):
            return
        deleting_open = self._same_path(self.session.path, path)
        if deleting_open and self.session.dirty:
            if not ask_yes_no(
                self,
                "Unsaved changes",
                "The open project has unsaved changes. Delete the file anyway?",
            ):
                return
        try:
            path.unlink()
        except OSError as exc:
            show_error(self, "Delete failed", f"Could not delete {path.name}. {exc}")
            return
        if deleting_open:
            if self.settings.last_project_path and self._same_path(Path(self.settings.last_project_path), path):
                self.settings.last_project_path = ""
            self.session.replace(Project.new_blank(), None, dirty=False, saved_at=None)
        elif self.stack.currentWidget() is self.project_page:
            self.project_page.on_show()
        self.statusBar().showMessage(f"Deleted {path.name}", 4000)

    def load_example(self, key: str, *, show_matrix: bool = True) -> None:
        if not self.confirm_continue():
            return
        try:
            project = build_example(key)
        except KeyError:
            show_error(self, "Example", "That example is not available.")
            return
        self.session.replace(project, None, dirty=True, saved_at=None)
        if show_matrix:
            self.show_page(3, force=True)
        self.statusBar().showMessage("Example loaded. It is not saved until you save it.", 6000)

    def reset_example(self) -> None:
        key = self.session.project.example_key
        if not key:
            show_info(self, "Reset example", "This project was not loaded from a built-in example.")
            return
        if not ask_yes_no(
            self,
            "Reset example",
            "Replace the open project with the original example? "
            "Edits in this window will be lost. The file on disk changes only when you save.",
        ):
            return
        fresh = build_example(key)
        fresh.id = self.session.project.id
        fresh.created = self.session.project.created
        self.session.replace(
            fresh,
            self.session.path,
            dirty=True,
            saved_at=self.session.saved_at,
        )
        self.statusBar().showMessage("Example reset. Save to write it back to disk.", 5000)

    def export_markdown(self) -> None:
        suggested = Path(self.settings.project_folder) / suggest_filename(
            self.session.project.title, "-ach-report.md"
        )
        path, _selected = QFileDialog.getSaveFileName(
            self,
            "Export Markdown",
            str(suggested),
            "Markdown (*.md)",
        )
        if not path:
            return
        if not path.lower().endswith(".md"):
            path += ".md"
        try:
            write_markdown(Path(path), self.session.project)
        except OSError as exc:
            show_error(self, "Export failed", str(exc))
            return
        self.statusBar().showMessage(f"Exported {path}", 5000)

    def export_pdf(self) -> None:
        suggested = Path(self.settings.project_folder) / suggest_filename(
            self.session.project.title, "-ach-report.pdf"
        )
        path, _selected = QFileDialog.getSaveFileName(
            self,
            "Export PDF",
            str(suggested),
            "PDF (*.pdf)",
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            write_pdf(Path(path), self.session.project)
        except OSError as exc:
            show_error(self, "Export failed", str(exc))
            return
        except Exception as exc:
            show_error(self, "Export failed", f"Could not write the PDF. {exc}")
            return
        self.statusBar().showMessage(f"Exported {path}", 5000)

    def change_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self,
            "Project folder",
            self.settings.project_folder,
        )
        if not folder:
            return
        self.settings.project_folder = folder
        error = self.settings.ensure_project_folder()
        if error:
            show_error(self, "Project folder", error)
            return
        self.settings.save()
        if self.stack.currentWidget() is self.project_page:
            self.project_page.on_show()
        self.statusBar().showMessage("Project folder updated", 3000)

    def reveal_folder(self) -> None:
        folder = self.settings.project_folder
        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            _open_folder(folder)
        except OSError as exc:
            show_error(self, "Show folder", str(exc))

    def toggle_theme(self) -> None:
        self.set_theme("light" if self.settings.theme == "dark" else "dark")

    def set_theme(self, mode: str) -> None:
        self.settings.theme = mode if mode in ("dark", "light") else "dark"
        apply_theme(self.settings.theme)
        action = self._theme_actions.get(self.settings.theme)
        if action is not None:
            action.setChecked(True)
        if self.stack.currentWidget() is self.matrix_page:
            self.matrix_page.table.viewport().update()
        self._refresh_chrome()

    def _restore_last_project(self) -> None:
        raw = self.settings.last_project_path
        if not raw:
            return
        path = Path(raw)
        if not path.exists():
            self.settings.last_project_path = ""
            return
        try:
            project, saved_at, warnings = load_project_file(path)
        except StorageError as exc:
            show_error(self, "Could not reopen the last project", str(exc))
            return
        self.session.replace(project, path, dirty=False, saved_at=saved_at)
        if warnings:
            self.statusBar().showMessage(warnings[0], 8000)

    def _restore_geometry(self) -> None:
        if not self.settings.geometry_hex:
            return
        try:
            self.restoreGeometry(QByteArray.fromHex(self.settings.geometry_hex.encode("ascii")))
        except (ValueError, TypeError):
            return
        if self.settings.maximized:
            self.showMaximized()

    def _persist_window(self) -> None:
        try:
            self.settings.geometry_hex = bytes(self.saveGeometry().toHex()).decode("ascii")
        except (TypeError, ValueError):
            self.settings.geometry_hex = ""
        self.settings.maximized = self.isMaximized()
        self.settings.last_page = self.stack.currentIndex()
        self.settings.last_project_path = str(self.session.path) if self.session.path else self.settings.last_project_path
        if self.session.path is None and not self.settings.last_project_path:
            self.settings.last_project_path = ""
        try:
            self.settings.save()
        except OSError as exc:
            self.statusBar().showMessage(f"Could not save window settings. {exc}", 6000)

    def closeEvent(self, event) -> None:
        if not self.confirm_continue():
            event.ignore()
            return
        self._persist_window()
        event.accept()

    @staticmethod
    def _same_path(left: Path | None, right: Path | None) -> bool:
        if left is None or right is None:
            return False
        try:
            return left.resolve() == right.resolve()
        except OSError:
            return Path(left) == Path(right)


def _asset_root() -> Path:
    """Folder that contains Logo/. A frozen build unpacks it beside the code."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parents[2]


def _brand_logo() -> QLabel | None:
    """HPi mark for the sidebar. The PNG is already transparent around the circle."""
    path = _asset_root() / "Logo" / "HPi_Logo_300.png"
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        return None
    screen = QApplication.primaryScreen()
    ratio = screen.devicePixelRatio() if screen is not None else 1.0
    pixels = max(1, int(round(76 * ratio)))
    scaled = pixmap.scaled(
        pixels,
        pixels,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    scaled.setDevicePixelRatio(ratio)
    label = QLabel()
    label.setObjectName("brandLogo")
    label.setPixmap(scaled)
    label.setFixedSize(76, 76)
    label.setToolTip("HPi")
    return label


def _open_folder(folder: str) -> None:
    if sys.platform == "win32":
        os.startfile(folder)  # type: ignore[attr-defined]
        return
    if sys.platform == "darwin":
        subprocess.run(["open", folder], check=False)
        return
    subprocess.run(["xdg-open", folder], check=False)


def _excepthook(exc_type, exc, traceback_object) -> None:
    import traceback

    from ach_analyst.settings import config_dir
    from ach_analyst.textutil import now_iso

    text = "".join(traceback.format_exception(exc_type, exc, traceback_object))
    try:
        log_path = config_dir() / "error.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n--- {now_iso()} ---\n{text}\n")
    except OSError:
        pass
    # A modal dialog here would hang an offscreen test if a bug is hit.
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        app = QApplication.instance()
        if app is not None:
            QMessageBox.critical(
                None,
                APP_NAME,
                f"Something went wrong.\n\n{exc}\n\nA local log was written under the {APP_NAME} settings folder.",
            )
    sys.__excepthook__(exc_type, exc, traceback_object)
