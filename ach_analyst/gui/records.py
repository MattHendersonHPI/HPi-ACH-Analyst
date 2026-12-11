"""Shared list-and-form editor for hypotheses and evidence.

The list owns selection. Field widgets write through to the model on each
edit, so switching rows does not need a separate save step. Signals are
blocked while a row is loaded, or a reload would mark the project dirty
and fight the cursor.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ach_analyst.gui.widgets import add_heading, banner, page_margins


class RecordListPage(QWidget):
    noun = "item"
    noun_plural = "items"
    empty_message = "Nothing here yet."

    def __init__(self, session, host, title: str, subtitle: str, reminder: str = ""):
        super().__init__()
        self.session = session
        self.host = host
        outer = QVBoxLayout(self)
        page_margins(outer)
        add_heading(outer, title, subtitle)
        if reminder:
            outer.addWidget(banner(reminder))

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(8)
        self.list = QListWidget()
        self.list.currentItemChanged.connect(self._on_selection_changed)
        self.count_label = QLabel()
        self.count_label.setObjectName("hint")
        button_row = QHBoxLayout()
        self.add_button = QPushButton("Add")
        self.add_button.setObjectName("primary")
        self.delete_button = QPushButton("Delete")
        self.up_button = QPushButton("Up")
        self.down_button = QPushButton("Down")
        for button in (self.add_button, self.delete_button, self.up_button, self.down_button):
            button_row.addWidget(button)
        self.add_button.clicked.connect(self._on_add)
        self.delete_button.clicked.connect(self._on_delete)
        self.up_button.clicked.connect(lambda: self._on_move(-1))
        self.down_button.clicked.connect(lambda: self._on_move(1))
        left_layout.addWidget(self.list, 1)
        left_layout.addWidget(self.count_label)
        left_layout.addLayout(button_row)
        self._install_shortcuts()

        self.form_host = QWidget()
        self.form = None  # subclasses build into form_host
        self._build_form(self.form_host)
        if isinstance(self.form, QFormLayout):
            # Extra splitter height stays under the fields, not between them.
            self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
            self.form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.form_host)

        self.right_stack = QStackedWidget()
        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setContentsMargins(12, 8, 0, 0)
        message = QLabel(self.empty_message)
        message.setWordWrap(True)
        message.setObjectName("pageSubtitle")
        empty_layout.addWidget(message)
        empty_layout.addStretch(1)
        self.right_stack.addWidget(empty)
        self.right_stack.addWidget(scroll)

        splitter.addWidget(left)
        splitter.addWidget(self.right_stack)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([300, 780])
        outer.addWidget(splitter, 1)

    def on_show(self) -> None:
        self.reload()

    def reload(self, select_id: str | None = None) -> None:
        if select_id is None:
            select_id = self._current_id()
        records = self._records()
        self.list.blockSignals(True)
        self.list.clear()
        chosen = None
        for number, record in enumerate(records, start=1):
            row = QListWidgetItem(self._row_label(record, number))
            row.setData(Qt.ItemDataRole.UserRole, record.id)
            self.list.addItem(row)
            if record.id == select_id:
                chosen = row
        if chosen is None and self.list.count():
            chosen = self.list.item(0)
        if chosen is not None:
            self.list.setCurrentItem(chosen)
        self.list.blockSignals(False)
        noun = self.noun if len(records) == 1 else self.noun_plural
        self.count_label.setText(f"{len(records)} {noun}")
        self._load_selected()

    def _install_shortcuts(self) -> None:
        delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.list)
        delete_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        delete_shortcut.activated.connect(self._on_delete)
        move_up = QShortcut(QKeySequence("Ctrl+Up"), self.list)
        move_up.setContext(Qt.ShortcutContext.WidgetShortcut)
        move_up.activated.connect(lambda: self._on_move(-1))
        move_down = QShortcut(QKeySequence("Ctrl+Down"), self.list)
        move_down.setContext(Qt.ShortcutContext.WidgetShortcut)
        move_down.activated.connect(lambda: self._on_move(1))

    def _current_id(self) -> str | None:
        item = self.list.currentItem()
        if item is None:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def _current_record(self):
        record_id = self._current_id()
        if not record_id:
            return None
        return self._record_by_id(record_id)

    def _on_selection_changed(self, *_args) -> None:
        self._load_selected()

    def _load_selected(self) -> None:
        record = self._current_record()
        self._update_move_buttons()
        if record is None:
            self.right_stack.setCurrentIndex(0)
            self.delete_button.setEnabled(False)
            return
        self.right_stack.setCurrentIndex(1)
        self.delete_button.setEnabled(True)
        widgets = self._form_widgets()
        for widget in widgets:
            widget.blockSignals(True)
        try:
            self._fill_form(record)
        finally:
            for widget in widgets:
                widget.blockSignals(False)

    def _update_move_buttons(self) -> None:
        row = self.list.currentRow()
        count = self.list.count()
        self.up_button.setEnabled(row > 0)
        self.down_button.setEnabled(0 <= row < count - 1)

    def _rename_current_row(self) -> None:
        record = self._current_record()
        row = self.list.currentItem()
        if record is None or row is None:
            return
        row.setText(self._row_label(record, self.list.currentRow() + 1))

    def _on_add(self) -> None:
        record = self._create_record()
        self.session.touch()
        self.reload(record.id)
        self._focus_new_record()

    def _on_delete(self) -> None:
        record = self._current_record()
        if record is None:
            return
        if not self._confirm_delete(record):
            return
        self._delete_record(record.id)
        self.session.touch()
        self.reload()

    def _on_move(self, delta: int) -> None:
        record = self._current_record()
        if record is None:
            return
        if not self._move_record(record.id, delta):
            return
        self.session.touch()
        self.reload(record.id)

    def _build_form(self, host: QWidget) -> None:
        raise NotImplementedError

    def _form_widgets(self) -> list:
        return []

    def _records(self) -> list:
        raise NotImplementedError

    def _record_by_id(self, record_id: str):
        raise NotImplementedError

    def _row_label(self, record, number: int) -> str:
        raise NotImplementedError

    def _fill_form(self, record) -> None:
        raise NotImplementedError

    def _create_record(self):
        raise NotImplementedError

    def _delete_record(self, record_id: str) -> None:
        raise NotImplementedError

    def _move_record(self, record_id: str, delta: int) -> bool:
        raise NotImplementedError

    def _confirm_delete(self, record) -> bool:
        return True

    def _focus_new_record(self) -> None:
        return None
