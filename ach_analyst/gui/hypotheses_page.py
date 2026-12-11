"""Hypothesis list and editor."""

from __future__ import annotations

from PyQt6.QtWidgets import QFormLayout, QLineEdit, QTextEdit, QWidget

from ach_analyst.gui.dialogs import ask_yes_no
from ach_analyst.gui.records import RecordListPage
from ach_analyst.textutil import short_text

REMINDER = (
    "Prefer hypotheses that are mutually exclusive, and as complete a set as you can make. "
    "This is a reminder. The program does not enforce it. Overlapping hypotheses make the scores "
    "hard to read, because one item then has to be judged against two stories that could both be true."
)


class HypothesesPage(RecordListPage):
    noun = "hypothesis"
    noun_plural = "hypotheses"
    empty_message = "Add a hypothesis. Give it a short title and write the claim in the description."

    def __init__(self, session, host):
        super().__init__(
            session,
            host,
            "Hypotheses",
            "The competing answers to the question. Score evidence against these columns.",
            REMINDER,
        )

    def _build_form(self, host: QWidget) -> None:
        self.form = QFormLayout(host)
        self.form.setContentsMargins(12, 0, 0, 0)
        self.form.setSpacing(10)
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Short name, shown on the matrix")
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("The precise claim. What would have to be true?")
        self.description_edit.setMinimumHeight(100)
        self.description_edit.setMaximumHeight(160)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Optional. What would count against this hypothesis?")
        self.notes_edit.setMinimumHeight(80)
        self.notes_edit.setMaximumHeight(140)
        self.form.addRow("Title", self.title_edit)
        self.form.addRow("Description", self.description_edit)
        self.form.addRow("Notes", self.notes_edit)
        self.title_edit.textEdited.connect(self._on_title)
        self.description_edit.textChanged.connect(self._on_description)
        self.notes_edit.textChanged.connect(self._on_notes)

    def _form_widgets(self) -> list:
        return [self.title_edit, self.description_edit, self.notes_edit]

    def _records(self) -> list:
        return self.session.project.ordered_hypotheses()

    def _record_by_id(self, record_id: str):
        return self.session.project.hypothesis_by_id(record_id)

    def _row_label(self, record, number: int) -> str:
        title = short_text(record.title, 48) or "Untitled hypothesis"
        return f"{number}. {title}"

    def _fill_form(self, record) -> None:
        self.title_edit.setText(record.title)
        self.description_edit.setPlainText(record.description)
        self.notes_edit.setPlainText(record.notes)

    def _create_record(self):
        return self.session.project.add_hypothesis()

    def _delete_record(self, record_id: str) -> None:
        self.session.project.remove_hypothesis(record_id)

    def _move_record(self, record_id: str, delta: int) -> bool:
        return self.session.project.move_hypothesis(record_id, delta)

    def _confirm_delete(self, record) -> bool:
        name = record.title.strip() or "Untitled hypothesis"
        return ask_yes_no(
            self,
            "Delete hypothesis",
            f"Delete “{name}”? Scores in this column will be removed.",
        )

    def _focus_new_record(self) -> None:
        self.title_edit.setFocus()
        self.title_edit.selectAll()

    def _on_title(self, text: str) -> None:
        record = self._current_record()
        if record is None:
            return
        record.title = text
        self.session.touch()
        self._rename_current_row()

    def _on_description(self) -> None:
        record = self._current_record()
        if record is None:
            return
        record.description = self.description_edit.toPlainText()
        self.session.touch()

    def _on_notes(self) -> None:
        record = self._current_record()
        if record is None:
            return
        record.notes = self.notes_edit.toPlainText()
        self.session.touch()
