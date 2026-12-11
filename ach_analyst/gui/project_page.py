"""Project library and the open project's question and notes."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ach_analyst.examples import example_catalog
from ach_analyst.gui.widgets import ElidedLabel, add_heading, banner, page_margins
from ach_analyst.storage import list_project_files
from ach_analyst.textutil import format_stamp, short_text


class ProjectPage(QWidget):
    def __init__(self, session, host):
        super().__init__()
        self.session = session
        self.host = host
        outer = QVBoxLayout(self)
        page_margins(outer)
        add_heading(
            outer,
            "Projects",
            "Each project is one JSON file in the folder below. Nothing is stored on a server.",
        )

        folder_row = QHBoxLayout()
        self.folder_label = ElidedLabel()
        self.folder_label.setObjectName("banner")
        change = QPushButton("Change folder")
        reveal = QPushButton("Show folder")
        refresh = QPushButton("Refresh")
        change.clicked.connect(self.host.change_folder)
        reveal.clicked.connect(self.host.reveal_folder)
        refresh.clicked.connect(self.on_show)
        folder_row.addWidget(self.folder_label, 1)
        folder_row.addWidget(change)
        folder_row.addWidget(reveal)
        folder_row.addWidget(refresh)
        outer.addLayout(folder_row)

        self.warning_banner = banner("", warning=True)
        self.warning_banner.setVisible(False)
        outer.addWidget(self.warning_banner)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        library_label = QLabel("Files in this folder")
        library_label.setObjectName("hint")
        self.library = QListWidget()
        self.library.itemDoubleClicked.connect(lambda *_: self._open_selected())
        library_buttons = QHBoxLayout()
        open_selected = QPushButton("Open")
        delete_selected = QPushButton("Delete")
        open_selected.clicked.connect(self._open_selected)
        delete_selected.clicked.connect(self._delete_selected)
        library_buttons.addWidget(open_selected)
        library_buttons.addWidget(delete_selected)
        library_buttons.addStretch(1)
        left_layout.addWidget(library_label)
        left_layout.addWidget(self.library, 1)
        left_layout.addLayout(library_buttons)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        open_label = QLabel("Open project")
        open_label.setObjectName("hint")
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Project title")
        self.question_edit = QTextEdit()
        self.question_edit.setPlaceholderText("The question or problem this matrix is trying to answer.")
        self.question_edit.setMinimumHeight(90)
        self.question_edit.setMaximumHeight(140)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Working notes. Conclusions and indicators live on the Summary page.")
        self.notes_edit.setMinimumHeight(100)
        self.notes_edit.setMaximumHeight(180)
        self.stamps = QLabel()
        self.stamps.setWordWrap(True)
        self.stamps.setObjectName("hint")
        actions = QHBoxLayout()
        new_button = QPushButton("New")
        open_button = QPushButton("Open file…")
        save_button = QPushButton("Save")
        save_button.setObjectName("primary")
        save_as_button = QPushButton("Save as")
        self.example_button = QPushButton("Load example")
        self.reset_button = QPushButton("Reset example")
        new_button.clicked.connect(self.host.new_project)
        open_button.clicked.connect(self.host.open_project)
        save_button.clicked.connect(self.host.save_project)
        save_as_button.clicked.connect(self.host.save_project_as)
        self.reset_button.clicked.connect(self.host.reset_example)
        self._fill_example_menu()
        actions.addWidget(new_button)
        actions.addWidget(open_button)
        actions.addWidget(save_button)
        actions.addWidget(save_as_button)
        actions.addWidget(self.example_button)
        actions.addWidget(self.reset_button)
        actions.addStretch(1)
        right_layout.addWidget(open_label)
        right_layout.addWidget(QLabel("Title"))
        right_layout.addWidget(self.title_edit)
        right_layout.addWidget(QLabel("Question"))
        right_layout.addWidget(self.question_edit)
        right_layout.addWidget(QLabel("Analyst notes"))
        right_layout.addWidget(self.notes_edit)
        right_layout.addWidget(self.stamps)
        right_layout.addLayout(actions)
        right_layout.addStretch(1)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([340, 760])
        outer.addWidget(splitter, 1)

        self.title_edit.textEdited.connect(self._on_title)
        self.question_edit.textChanged.connect(self._on_question)
        self.notes_edit.textChanged.connect(self._on_notes)
        self.session.persistence_changed.connect(self._refresh_stamps)

    def _fill_example_menu(self) -> None:
        menu = QMenu(self.example_button)
        for key, title, blurb in example_catalog():
            action = menu.addAction(title)
            action.setToolTip(blurb)
            action.triggered.connect(lambda checked=False, example_key=key: self.host.load_example(example_key))
        self.example_button.setMenu(menu)

    def on_show(self) -> None:
        self.folder_label.set_full_text(self.session.settings.project_folder)
        self._reload_library()
        self._load_form()
        self._refresh_stamps()

    def _reload_library(self) -> None:
        folder = Path(self.session.settings.project_folder)
        summaries, warnings = list_project_files(folder)
        self.library.clear()
        open_path = None
        if self.session.path is not None:
            try:
                open_path = self.session.path.resolve()
            except OSError:
                open_path = self.session.path
        for summary in summaries:
            path = Path(summary["path"])
            title = short_text(summary["title"], 42) or "Untitled project"
            stamp = format_stamp(summary["modified"])
            suffix = ""
            try:
                if open_path is not None and path.resolve() == open_path:
                    suffix = "   · open"
                    if self.session.dirty:
                        title = short_text(self.session.project.title, 42) or title
            except OSError:
                pass
            item = QListWidgetItem(f"{title}{suffix}    {stamp}")
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(summary["question"] or str(path))
            self.library.addItem(item)
        if warnings:
            self.warning_banner.setText("\n".join(warnings[:4]))
            self.warning_banner.setVisible(True)
        else:
            self.warning_banner.clear()
            self.warning_banner.setVisible(False)

    def _load_form(self) -> None:
        project = self.session.project
        for widget in (self.title_edit, self.question_edit, self.notes_edit):
            widget.blockSignals(True)
        self.title_edit.setText(project.title)
        self.question_edit.setPlainText(project.question)
        self.notes_edit.setPlainText(project.analyst_notes)
        for widget in (self.title_edit, self.question_edit, self.notes_edit):
            widget.blockSignals(False)
        self.reset_button.setVisible(bool(project.example_key))

    def _refresh_stamps(self) -> None:
        project = self.session.project
        saved = format_stamp(self.session.saved_at) if self.session.saved_at else "not saved"
        state = "Unsaved changes" if self.session.dirty else "Saved to disk" if self.session.path else "Not saved yet"
        self.stamps.setText(
            f"Created {format_stamp(project.created)}  ·  "
            f"Modified {format_stamp(project.modified)}  ·  "
            f"File {saved}  ·  {state}"
        )
        self.reset_button.setVisible(bool(project.example_key))

    def _on_title(self, text: str) -> None:
        self.session.project.title = text
        self.session.touch()

    def _on_question(self) -> None:
        self.session.project.question = self.question_edit.toPlainText()
        self.session.touch()

    def _on_notes(self) -> None:
        self.session.project.analyst_notes = self.notes_edit.toPlainText()
        self.session.touch()

    def _selected_path(self) -> Path | None:
        item = self.library.currentItem()
        if item is None:
            return None
        return Path(item.data(Qt.ItemDataRole.UserRole))

    def _open_selected(self) -> None:
        path = self._selected_path()
        if path is not None:
            self.host.open_path(path)

    def _delete_selected(self) -> None:
        path = self._selected_path()
        if path is not None:
            self.host.delete_project_file(path)
